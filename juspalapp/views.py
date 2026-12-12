import logging

from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework import viewsets
from rest_framework import status
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from django.db import transaction
from django.db.models import Case, When, Value, IntegerField, Count, Q, OuterRef, Subquery, F
from .serializers import *
from .models import *
from adminapp.models import *
from . import chatbot
# Create your views here.


#----------------------------------------------------------------------------------------------------------
# USER API'S
#----------------------------------------------------------------------------------------------------------

#----------------------------------------------------------------------------------------------------------
# User Creation
#----------------------------------------------------------------------------------------------------------
class UserCreateView(APIView):
    serializer_class = UserRegSerializers
    parser_classes = [MultiPartParser, FormParser]

    @swagger_auto_schema(
        operation_summary="Register a new user",
        request_body=UserRegSerializers,
        responses={201: UserRegSerializers, 400: "Validation errors"},
        tags=["User"],
    )
    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        if serializer.is_valid():
            serializer.save()
            success_response = {
                "message": "User created successfully!",
                "role": "user",
                "data": serializer.data
            }
            return Response(success_response, status=status.HTTP_201_CREATED)

        error_response = {
            "message": "User creation failed. Please check the input.",
            "errors": serializer.errors
        }
        return Response(error_response, status=status.HTTP_400_BAD_REQUEST)
#-----------------------------------------------------------------------------------------------------------
# User Login
#-----------------------------------------------------------------------------------------------------------
class loginCreateView(APIView):
    serializer_class = loginSerializers

    @swagger_auto_schema(
        operation_summary="User login",
        request_body=loginSerializers,
        responses={200: "Login successful", 400: "Invalid credentials"},
        tags=["User"],
    )
    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data)

        if serializer.is_valid():
            password = serializer.validated_data['password']
            email = serializer.validated_data['email']

            # Authenticate user
            user = userreg.objects.filter(email=email).first()
            if user and user.password == password:
                return Response({'message': 'User Login successful','id':user.id,'role': 'user','email':user.email,'password':user.password,'username':user.fullname}, status=status.HTTP_200_OK)
            else:
                return Response({'error': 'Invalid credentials'}, status=status.HTTP_400_BAD_REQUEST)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

#-----------------------------------------------------------------------------------------------------------
# User profile
#-----------------------------------------------------------------------------------------------------------
class UserProfileView(APIView):
    """GET /userapp/profile/<id>/ — view a user's profile."""
    serializer_class = UserProfileSerializer

    @swagger_auto_schema(
        operation_summary="View user profile",
        responses={200: UserProfileSerializer, 404: "User not found"},
        tags=["Profile"],
    )
    def get(self, request, pk):
        user = userreg.objects.filter(pk=pk).first()
        if not user:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
        serializer = self.serializer_class(user, context={'request': request})
        return Response({'message': 'Profile fetched successfully', 'data': serializer.data},
                        status=status.HTTP_200_OK)

#-----------------------------------------------------------------------------------------------------------
# User Profile Update
#-----------------------------------------------------------------------------------------------------------
class UserProfileUpdateView(APIView):
    """PUT/PATCH /userapp/profile/<id>/edit/ — edit a user's profile (multipart/form-data, supports image upload)."""
    serializer_class = UserProfileUpdateSerializer
    parser_classes = [MultiPartParser, FormParser]

    def _update(self, request, pk):
        user = userreg.objects.filter(pk=pk).first()
        if not user:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
        serializer = self.serializer_class(user, data=request.data, partial=True,
                                           context={'request': request})
        if serializer.is_valid():
            serializer.save()
            return Response({'message': 'Profile updated successfully', 'data': serializer.data},
                            status=status.HTTP_200_OK)
        return Response({'message': 'Profile update failed. Please check the input.',
                         'errors': serializer.errors},
                        status=status.HTTP_400_BAD_REQUEST)

    @swagger_auto_schema(
        operation_summary="Edit user profile (full update)",
        request_body=UserProfileUpdateSerializer,
        responses={200: UserProfileUpdateSerializer, 400: "Validation errors", 404: "User not found"},
        tags=["Profile"],
    )
    def put(self, request, pk):
        return self._update(request, pk)

    @swagger_auto_schema(
        operation_summary="Edit user profile (partial update)",
        request_body=UserProfileUpdateSerializer,
        responses={200: UserProfileUpdateSerializer, 400: "Validation errors", 404: "User not found"},
        tags=["Profile"],
    )
    def patch(self, request, pk):
        return self._update(request, pk)


#-----------------------------------------------------------------------------------------------------------
# Complaint API's
#-----------------------------------------------------------------------------------------------------------

logger = logging.getLogger(__name__)


def predict_social_priority(text):
    """
    Predict a Social complaint's priority with the ML model in ai_model/.
    Returns (priority, confidence %) or (None, None) if prediction isn't possible,
    so a model problem never blocks a citizen from filing a complaint.
    The model is imported lazily: it loads once, on the first Social complaint.
    """
    try:
        from ai_model.predict_priority import predict_priority
        label, confidence = predict_priority(text)
        label = str(label)
        if label not in Complaints.Priority.values:
            logger.warning("Priority model returned unknown label %r", label)
            return None, None
        return label, float(confidence)
    except Exception:
        logger.exception("Priority prediction failed")
        return None, None


class ComplaintCreateView(APIView):
    """
    POST /userapp/complaints/create/ — file a Social or Personal complaint.
    Accepts multipart/form-data (needed for photo uploads) or JSON (no files).
    """
    serializer_class = ComplaintCreateSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    @swagger_auto_schema(
        operation_summary="File a complaint (Social or Personal)",
        operation_description=(
            "Social complaints get their priority predicted automatically from the description "
            "by the ML model. Personal complaints have no priority. "
            "Send multipart/form-data to upload photos, or application/json when there are no files."
        ),
        # Docs show the form-data version so Swagger UI keeps its file upload fields
        consumes=['multipart/form-data', 'application/x-www-form-urlencoded'],
        request_body=ComplaintCreateSerializer,
        responses={201: ComplaintCreateSerializer, 400: "Validation errors"},
        tags=["Complaints"],
    )
    def post(self, request):
        serializer = self.serializer_class(data=request.data, context={'request': request})
        if not serializer.is_valid():
            return Response({'message': 'Complaint submission failed. Please check the input.',
                             'errors': serializer.errors},
                            status=status.HTTP_400_BAD_REQUEST)

        extra = {}
        confidence = None
        if serializer.validated_data['complaint_type'] == Complaints.ComplaintType.SOCIAL:
            priority, confidence = predict_social_priority(serializer.validated_data['description'])
            extra['priority'] = priority

        complaint = serializer.save(**extra)
        response = {
            'message': f"Complaint {complaint.complaint_id} submitted successfully!",
            'data': ComplaintSerializer(complaint, context={'request': request}).data,
        }
        if complaint.complaint_type == Complaints.ComplaintType.SOCIAL:
            response['priority_confidence'] = confidence
        return Response(response, status=status.HTTP_201_CREATED)


class UserComplaintListView(APIView):
    """GET /userapp/complaints/user/<user_id>/ — all complaints filed by a user."""
    serializer_class = ComplaintSerializer

    @swagger_auto_schema(
        operation_summary="List a user's complaints",
        manual_parameters=[
            openapi.Parameter('type', openapi.IN_QUERY, type=openapi.TYPE_STRING,
                              enum=Complaints.ComplaintType.values,
                              description="Filter by complaint type"),
            openapi.Parameter('status', openapi.IN_QUERY, type=openapi.TYPE_STRING,
                              enum=Complaints.Status.values,
                              description="Filter by status"),
        ],
        responses={200: ComplaintSerializer(many=True), 404: "User not found"},
        tags=["Complaints"],
    )
    def get(self, request, user_id):
        if not userreg.objects.filter(pk=user_id).exists():
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)

        complaints = Complaints.objects.filter(user_id=user_id).select_related('category', 'assigned_officer')
        complaint_type = request.query_params.get('type')
        status_filter = request.query_params.get('status')
        if complaint_type:
            complaints = complaints.filter(complaint_type=complaint_type)
        if status_filter:
            complaints = complaints.filter(status_code=status_filter)

        serializer = self.serializer_class(complaints, many=True, context={'request': request})
        return Response({'message': 'Complaints fetched successfully',
                         'count': len(serializer.data),
                         'data': serializer.data},
                        status=status.HTTP_200_OK)


class ComplaintDetailView(APIView):
    """GET /userapp/complaints/<complaint_id>/ — one complaint, e.g. SOC-2026-0001."""
    serializer_class = ComplaintSerializer

    @swagger_auto_schema(
        operation_summary="Get complaint details by complaint ID",
        responses={200: ComplaintSerializer, 404: "Complaint not found"},
        tags=["Complaints"],
    )
    def get(self, request, complaint_id):
        complaint = (Complaints.objects.select_related('category', 'assigned_officer')
                     .filter(complaint_id=complaint_id).first())
        if not complaint:
            return Response({'error': 'Complaint not found'}, status=status.HTTP_404_NOT_FOUND)
        serializer = self.serializer_class(complaint, context={'request': request})
        return Response({'message': 'Complaint fetched successfully', 'data': serializer.data},
                        status=status.HTTP_200_OK)


#-----------------------------------------------------------------------------------------------------------
# Legal Aid Chatbot API's (Google Gemini)
#-----------------------------------------------------------------------------------------------------------

ELIGIBILITY_LABELS = {
    'likely_eligible': 'Likely eligible for free legal aid',
    'possibly_eligible': 'Possibly eligible for free legal aid',
    'not_eligible': 'Probably not eligible for free legal aid',
    'need_more_info': 'Need more details to check eligibility',
    'not_applicable': None,
}


#-----------------------------------------------------------------------------------------------------------
# Chatbot Ask API
#-----------------------------------------------------------------------------------------------------------
class ChatbotAskView(APIView):
    """POST /userapp/chatbot/ask/ — ask the legal aid assistant."""

    serializer_class = ChatAskSerializer
    parser_classes = [JSONParser, FormParser, MultiPartParser]

    @swagger_auto_schema(
        operation_summary="Ask the legal aid chatbot",
        operation_description=(
            "Send a question to the JusPal legal aid assistant. "
            "The chatbot does not save messages or conversation history."
        ),
        request_body=ChatAskSerializer,
        responses={
            200: "Assistant reply",
            400: "Validation errors",
            503: "Chatbot unavailable"
        },
        tags=["Legal Aid Chatbot"],
    )
    def post(self, request):
        serializer = self.serializer_class(data=request.data)

        if not serializer.is_valid():
            return Response(
                {
                    'message': 'Please check the input.',
                    'errors': serializer.errors
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        question = serializer.validated_data['message']

        try:
            # No conversation history is passed
            answer = chatbot.ask_legal_assistant([], question)

        except chatbot.ChatbotUnavailable as exc:
            return Response(
                {'message': str(exc)},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

        answer['eligibility_label'] = ELIGIBILITY_LABELS.get(
            answer['eligibility']
        )

        return Response(
            {
                'message': 'Reply generated successfully',
                'data': {
                    **answer,
                    'disclaimer': chatbot.DISCLAIMER
                }
            },
            status=status.HTTP_200_OK
        )

#-----------------------------------------------------------------------------------------------------------
# Feedback API
#-----------------------------------------------------------------------------------------------------------

class FeedbackViewSet(viewsets.ModelViewSet):
    """ViewSet for managing feedback"""
    queryset = Feedback.objects.all()
    serializer_class = FeedbackSerializer

#-----------------------------------------------------------------------------------------------------------
# Officer API's
#-----------------------------------------------------------------------------------------------------------


#----------------------------------------------------------------------------------------------------------Officer Loginpdate
# Officer Login API
#-----------------------------------------------------------------------------------------------------------
class OfficerLoginView(APIView):
    serializer_class = OfficerLoginSerializer

    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        if serializer.is_valid():
            officer = serializer.validated_data
            return Response({"message": "Login successful", "id":officer.id,"officer_id": officer.officer_id,"password":officer.Password}, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


#-----------------------------------------------------------------------------------------------------------
# Officer Profile API's
#-----------------------------------------------------------------------------------------------------------
#-----------------------------------------------------------------------------------------------------------
# Officer Profile View API's
#-----------------------------------------------------------------------------------------------------------
class OfficerProfileView(APIView):
    """GET /userapp/officer/profile/<id>/ — view an officer's profile."""
    serializer_class = OfficerProfileSerializer

    @swagger_auto_schema(
        operation_summary="View officer profile",
        responses={200: OfficerProfileSerializer, 404: "Officer not found"},
        tags=["Officer Profile"],
    )
    def get(self, request, pk):
        officer = Officer.objects.select_related('category').filter(pk=pk).first()
        if not officer:
            return Response({'error': 'Officer not found'}, status=status.HTTP_404_NOT_FOUND)
        serializer = self.serializer_class(officer, context={'request': request})
        return Response({'message': 'Profile fetched successfully', 'data': serializer.data},
                        status=status.HTTP_200_OK)


#-----------------------------------------------------------------------------------------------------------
# Officer Profile Update API
#-----------------------------------------------------------------------------------------------------------
class OfficerProfileUpdateView(APIView):
    """
    PUT/PATCH /userapp/officer/profile/<id>/edit/ — edit an officer's profile.
    officer_id and Password cannot be changed here (they are ignored if sent).
    """
    serializer_class = OfficerProfileUpdateSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def _update(self, request, pk):
        officer = Officer.objects.select_related('category').filter(pk=pk).first()
        if not officer:
            return Response({'error': 'Officer not found'}, status=status.HTTP_404_NOT_FOUND)
        serializer = self.serializer_class(officer, data=request.data, partial=True,
                                           context={'request': request})
        if serializer.is_valid():
            serializer.save()
            return Response({'message': 'Profile updated successfully', 'data': serializer.data},
                            status=status.HTTP_200_OK)
        return Response({'message': 'Profile update failed. Please check the input.',
                         'errors': serializer.errors},
                        status=status.HTTP_400_BAD_REQUEST)

    @swagger_auto_schema(
        operation_summary="Edit officer profile (full update)",
        consumes=['multipart/form-data', 'application/x-www-form-urlencoded'],
        request_body=OfficerProfileUpdateSerializer,
        responses={200: OfficerProfileUpdateSerializer, 400: "Validation errors", 404: "Officer not found"},
        tags=["Officer Profile"],
    )
    def put(self, request, pk):
        return self._update(request, pk)

    @swagger_auto_schema(
        operation_summary="Edit officer profile (partial update)",
        consumes=['multipart/form-data', 'application/x-www-form-urlencoded'],
        request_body=OfficerProfileUpdateSerializer,
        responses={200: OfficerProfileUpdateSerializer, 400: "Validation errors", 404: "Officer not found"},
        tags=["Officer Profile"],
    )
    def patch(self, request, pk):
        return self._update(request, pk)


#-----------------------------------------------------------------------------------------------------------
# Officer Assigned Complaints API's
#-----------------------------------------------------------------------------------------------------------

# Critical first, then High, Medium, Low; complaints with no priority (Personal) last
PRIORITY_ORDER = Case(
    When(priority=Complaints.Priority.CRITICAL, then=Value(0)),
    When(priority=Complaints.Priority.HIGH, then=Value(1)),
    When(priority=Complaints.Priority.MEDIUM, then=Value(2)),
    When(priority=Complaints.Priority.LOW, then=Value(3)),
    default=Value(4),
    output_field=IntegerField(),
)


def officer_summary(officer):
    """Small officer block shown at the top of the officer complaint responses."""
    return {
        'id': officer.id,
        'officer_id': officer.officer_id,
        'officer_name': officer.Fullname,
        'department': officer.category.name if officer.category_id else None,
    }


#-----------------------------------------------------------------------------------------------------------
# Officer Assigned Complaint List API
#-----------------------------------------------------------------------------------------------------------
class OfficerAssignedComplaintListView(APIView):
    """GET /userapp/officer/<officer_pk>/complaints/ — complaints the admin assigned to this officer."""
    serializer_class = ComplaintSerializer

    @swagger_auto_schema(
        operation_summary="List complaints assigned to an officer",
        operation_description="Sorted by priority (Critical first), then newest first. "
                              "`counts` gives the officer's totals per status (ignores filters).",
        manual_parameters=[
            openapi.Parameter('type', openapi.IN_QUERY, type=openapi.TYPE_STRING,
                              enum=Complaints.ComplaintType.values, description="Filter by complaint type"),
            openapi.Parameter('status', openapi.IN_QUERY, type=openapi.TYPE_STRING,
                              enum=Complaints.Status.values, description="Filter by status"),
            openapi.Parameter('priority', openapi.IN_QUERY, type=openapi.TYPE_STRING,
                              enum=Complaints.Priority.values, description="Filter by priority"),
        ],
        responses={200: ComplaintSerializer(many=True), 404: "Officer not found"},
        tags=["Officer Complaints"],
    )
    def get(self, request, officer_pk):
        officer = Officer.objects.select_related('category').filter(pk=officer_pk).first()
        if not officer:
            return Response({'error': 'Officer not found'}, status=status.HTTP_404_NOT_FOUND)

        assigned = Complaints.objects.filter(assigned_officer_id=officer_pk)
        counts = assigned.aggregate(
            total=Count('id'),
            pending=Count('id', filter=Q(status_code=Complaints.Status.PENDING)),
            in_progress=Count('id', filter=Q(status_code=Complaints.Status.IN_PROGRESS)),
            resolved=Count('id', filter=Q(status_code=Complaints.Status.RESOLVED)),
            closed=Count('id', filter=Q(status_code=Complaints.Status.CLOSED)),
        )

        complaints = assigned.select_related('category', 'assigned_officer')
        complaint_type = request.query_params.get('type')
        status_filter = request.query_params.get('status')
        priority = request.query_params.get('priority')
        if complaint_type:
            complaints = complaints.filter(complaint_type=complaint_type)
        if status_filter:
            complaints = complaints.filter(status_code=status_filter)
        if priority:
            complaints = complaints.filter(priority=priority)
        complaints = complaints.order_by(PRIORITY_ORDER, '-created_at')

        serializer = self.serializer_class(complaints, many=True, context={'request': request})
        return Response({'message': 'Assigned complaints fetched successfully',
                         'officer': officer_summary(officer),
                         'counts': counts,
                         'count': len(serializer.data),
                         'data': serializer.data},
                        status=status.HTTP_200_OK)


#-----------------------------------------------------------------------------------------------------------
# Officer Assigned Complaint Detail API
#-----------------------------------------------------------------------------------------------------------
class OfficerAssignedComplaintDetailView(APIView):
    """GET /userapp/officer/<officer_pk>/complaints/<complaint_id>/ — one complaint assigned to this officer."""
    serializer_class = ComplaintSerializer

    @swagger_auto_schema(
        operation_summary="Get an assigned complaint's details",
        operation_description="Returns 404 if the complaint isn't assigned to this officer.",
        responses={200: ComplaintSerializer, 404: "Officer or complaint not found"},
        tags=["Officer Complaints"],
    )
    def get(self, request, officer_pk, complaint_id):
        officer = Officer.objects.select_related('category').filter(pk=officer_pk).first()
        if not officer:
            return Response({'error': 'Officer not found'}, status=status.HTTP_404_NOT_FOUND)

        complaint = (Complaints.objects.select_related('category', 'assigned_officer')
                     .filter(complaint_id=complaint_id, assigned_officer_id=officer_pk).first())
        if not complaint:
            return Response({'error': 'Complaint not found or not assigned to this officer'},
                            status=status.HTTP_404_NOT_FOUND)
        serializer = self.serializer_class(complaint, context={'request': request})
        return Response({'message': 'Complaint fetched successfully',
                         'officer': officer_summary(officer),
                         'data': serializer.data},
                        status=status.HTTP_200_OK)


#-----------------------------------------------------------------------------------------------------------
# Officer Complaint Update API
#-----------------------------------------------------------------------------------------------------------
class OfficerComplaintUpdateView(APIView):
    """
    PATCH/PUT /userapp/officer/<officer_pk>/complaints/<complaint_id>/update/
    Personal: status_code + remarks (required).
    Social:   status_code + proof_of_work image (required unless already uploaded), remarks optional.
    """
    serializer_class = OfficerComplaintUpdateSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def _update(self, request, officer_pk, complaint_id):
        if not Officer.objects.filter(pk=officer_pk).exists():
            return Response({'error': 'Officer not found'}, status=status.HTTP_404_NOT_FOUND)

        complaint = (Complaints.objects.select_related('category', 'assigned_officer')
                     .filter(complaint_id=complaint_id, assigned_officer_id=officer_pk).first())
        if not complaint:
            return Response({'error': 'Complaint not found or not assigned to this officer'},
                            status=status.HTTP_404_NOT_FOUND)

        serializer = self.serializer_class(complaint, data=request.data, context={'request': request})
        if not serializer.is_valid():
            return Response({'message': 'Complaint update failed. Please check the input.',
                             'errors': serializer.errors},
                            status=status.HTTP_400_BAD_REQUEST)

        # Replace the old proof image file when a new one is uploaded
        old_proof = complaint.proof_of_work.name if complaint.proof_of_work else None
        complaint = serializer.save()
        if old_proof and complaint.proof_of_work.name != old_proof:
            complaint.proof_of_work.storage.delete(old_proof)

        return Response({'message': f"Complaint {complaint.complaint_id} updated to {complaint.status_code}.",
                         'data': ComplaintSerializer(complaint, context={'request': request}).data},
                        status=status.HTTP_200_OK)

    _schema = dict(
        operation_description=(
            "**Personal:** `status_code` and `remarks` are required; `proof_of_work` is ignored.\n\n"
            "**Social:** `status_code` and `proof_of_work` (image) are required — proof can be skipped "
            "only if one was already uploaded; `remarks` is optional.\n\n"
            "Send multipart/form-data to upload the proof image."
        ),
        consumes=['multipart/form-data', 'application/x-www-form-urlencoded'],
        request_body=OfficerComplaintUpdateSerializer,
        responses={200: ComplaintSerializer, 400: "Validation errors",
                   404: "Officer or complaint not found"},
        tags=["Officer Complaints"],
    )

    @swagger_auto_schema(operation_summary="Update an assigned complaint (status / remarks / proof of work)", **_schema)
    def patch(self, request, officer_pk, complaint_id):
        return self._update(request, officer_pk, complaint_id)

    @swagger_auto_schema(operation_summary="Update an assigned complaint (PUT)", **_schema)
    def put(self, request, officer_pk, complaint_id):
        return self._update(request, officer_pk, complaint_id)



#-----------------------------------------------------------------------------------------------------------
# Legal Awareness Content API's (read-only; only published content is returned)
#-----------------------------------------------------------------------------------------------------------

AWARENESS_FILTER_PARAMS = [
    openapi.Parameter('category', openapi.IN_QUERY, type=openapi.TYPE_INTEGER,
                      description="Department (category) ID"),
    openapi.Parameter('language', openapi.IN_QUERY, type=openapi.TYPE_STRING,
                      enum=ContentLanguage.values, description="Content language"),
    openapi.Parameter('q', openapi.IN_QUERY, type=openapi.TYPE_STRING, description="Search text"),
]


def filter_awareness(request, queryset, search_fields):
    """Published items only, filtered by ?category=, ?language= and ?q=."""
    queryset = queryset.filter(is_published=True).select_related('category')
    category = request.query_params.get('category', '')
    language = request.query_params.get('language', '')
    q = request.query_params.get('q', '').strip()
    if category.isdigit():
        queryset = queryset.filter(category_id=category)
    if language in ContentLanguage.values:
        queryset = queryset.filter(language=language)
    if q:
        query = Q()
        for field in search_fields:
            query |= Q(**{f'{field}__icontains': q})
        queryset = queryset.filter(query)
    return queryset


#-----------------------------------------------------------------------------------------------------------
# Awareness Home API
#-----------------------------------------------------------------------------------------------------------
class AwarenessHomeView(APIView):
    """GET /userapp/awareness/ — everything the app's Legal Awareness home screen needs in one call."""

    @swagger_auto_schema(
        operation_summary="Legal Awareness home screen",
        operation_description="Latest and most-read articles, top FAQs and recent infographics, plus totals. "
                              "Supports ?language= to show one language only.",
        manual_parameters=[AWARENESS_FILTER_PARAMS[1]],
        responses={200: "Home screen content"},
        tags=["Legal Awareness"],
    )
    def get(self, request):
        articles = filter_awareness(request, Article.objects.all(), [])
        faqs = filter_awareness(request, FAQ.objects.all(), [])
        infographics = filter_awareness(request, Infographic.objects.all(), [])
        return Response({
            'message': 'Legal awareness content fetched successfully',
            'counts': {
                'articles': articles.count(),
                'faqs': faqs.count(),
                'infographics': infographics.count(),
            },
            'latest_articles': ArticleListSerializer(articles.order_by('-created_at')[:5], many=True).data,
            'popular_articles': ArticleListSerializer(articles.order_by('-views', '-created_at')[:5], many=True).data,
            'faqs': FAQSerializer(faqs.order_by('order', 'id')[:6], many=True).data,
            'infographics': InfographicSerializer(infographics.order_by('-created_at')[:6], many=True).data,
        }, status=status.HTTP_200_OK)


#-----------------------------------------------------------------------------------------------------------
# Awareness Categories API
#-----------------------------------------------------------------------------------------------------------
class AwarenessCategoryListView(APIView):
    """GET /userapp/awareness/categories/ — departments that have published content, with counts."""

    @swagger_auto_schema(
        operation_summary="Departments with awareness content (for filter chips)",
        responses={200: "Categories with content counts"},
        tags=["Legal Awareness"],
    )
    def get(self, request):
        categories = (Category.objects
                      .annotate(articles_count=Count('articles', filter=Q(articles__is_published=True), distinct=True),
                                faqs_count=Count('faqs', filter=Q(faqs__is_published=True), distinct=True),
                                infographics_count=Count('infographics', filter=Q(infographics__is_published=True),
                                                         distinct=True))
                      .order_by('name'))
        data = [
            {'id': c.id, 'name': c.name, 'articles': c.articles_count, 'faqs': c.faqs_count,
             'infographics': c.infographics_count}
            for c in categories
            if c.articles_count or c.faqs_count or c.infographics_count
        ]
        return Response({'message': 'Categories fetched successfully', 'count': len(data), 'data': data},
                        status=status.HTTP_200_OK)


#-----------------------------------------------------------------------------------------------------------
# Article List API
#-----------------------------------------------------------------------------------------------------------
class ArticleListView(APIView):
    """GET /userapp/awareness/articles/ — published articles (cards, without full content)."""
    serializer_class = ArticleListSerializer

    @swagger_auto_schema(
        operation_summary="List articles",
        operation_description="Newest first; use ?sort=popular for most-read first.",
        manual_parameters=AWARENESS_FILTER_PARAMS + [
            openapi.Parameter('sort', openapi.IN_QUERY, type=openapi.TYPE_STRING,
                              enum=['latest', 'popular'], description="Sort order (default latest)"),
        ],
        responses={200: ArticleListSerializer(many=True)},
        tags=["Legal Awareness"],
    )
    def get(self, request):
        articles = filter_awareness(request, Article.objects.all(), ['title', 'summary', 'content'])
        if request.query_params.get('sort') == 'popular':
            articles = articles.order_by('-views', '-created_at')
        serializer = self.serializer_class(articles, many=True)
        return Response({'message': 'Articles fetched successfully',
                         'count': len(serializer.data),
                         'data': serializer.data},
                        status=status.HTTP_200_OK)


#-----------------------------------------------------------------------------------------------------------
# Article Detail API
#-----------------------------------------------------------------------------------------------------------
class ArticleDetailView(APIView):
    """GET /userapp/awareness/articles/<slug>/ — one full article; counts a view."""
    serializer_class = ArticleDetailSerializer

    @swagger_auto_schema(
        operation_summary="Get an article (full content)",
        operation_description="Adds one to the article's view count and returns up to 3 related articles "
                              "from the same department.",
        responses={200: ArticleDetailSerializer, 404: "Article not found"},
        tags=["Legal Awareness"],
    )
    def get(self, request, slug):
        article = Article.objects.select_related('category').filter(slug=slug, is_published=True).first()
        if not article:
            return Response({'error': 'Article not found'}, status=status.HTTP_404_NOT_FOUND)

        # Atomic increment, so simultaneous readers don't overwrite each other's count
        Article.objects.filter(pk=article.pk).update(views=F('views') + 1)
        article.refresh_from_db(fields=['views'])

        related = Article.objects.none()
        if article.category_id:
            related = (Article.objects.filter(is_published=True, category_id=article.category_id)
                       .exclude(pk=article.pk).select_related('category').order_by('-views', '-created_at')[:3])

        return Response({'message': 'Article fetched successfully',
                         'data': self.serializer_class(article).data,
                         'related_articles': ArticleListSerializer(related, many=True).data},
                        status=status.HTTP_200_OK)


#-----------------------------------------------------------------------------------------------------------
# FAQ List API
#-----------------------------------------------------------------------------------------------------------
class FAQListView(APIView):
    """GET /userapp/awareness/faqs/ — published FAQs."""
    serializer_class = FAQSerializer

    @swagger_auto_schema(
        operation_summary="List FAQs",
        operation_description="Sorted by department, then the admin-set order. "
                              "`grouped` lists the same FAQs grouped by department.",
        manual_parameters=AWARENESS_FILTER_PARAMS,
        responses={200: FAQSerializer(many=True)},
        tags=["Legal Awareness"],
    )
    def get(self, request):
        faqs = (filter_awareness(request, FAQ.objects.all(), ['question', 'answer'])
                .order_by('category__name', 'order', 'id'))
        data = self.serializer_class(faqs, many=True).data

        groups = {}
        for item in data:
            key = item['category'] or 0
            group = groups.setdefault(key, {'category': item['category'],
                                            'category_name': item['category_name'] or 'General',
                                            'faqs': []})
            group['faqs'].append(item)
        grouped = sorted(groups.values(), key=lambda g: (g['category'] is None, g['category_name']))

        return Response({'message': 'FAQs fetched successfully',
                         'count': len(data),
                         'data': data,
                         'grouped': grouped},
                        status=status.HTTP_200_OK)


#-----------------------------------------------------------------------------------------------------------
# Infographic List API
#-----------------------------------------------------------------------------------------------------------
class InfographicListView(APIView):
    """GET /userapp/awareness/infographics/ — published infographics, newest first."""
    serializer_class = InfographicSerializer

    @swagger_auto_schema(
        operation_summary="List infographics",
        manual_parameters=AWARENESS_FILTER_PARAMS,
        responses={200: InfographicSerializer(many=True)},
        tags=["Legal Awareness"],
    )
    def get(self, request):
        infographics = filter_awareness(request, Infographic.objects.all(), ['title', 'description'])
        serializer = self.serializer_class(infographics, many=True)
        return Response({'message': 'Infographics fetched successfully',
                         'count': len(serializer.data),
                         'data': serializer.data},
                        status=status.HTTP_200_OK)
