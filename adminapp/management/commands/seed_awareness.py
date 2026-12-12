"""
Load demo Legal Awareness content (articles, FAQs, infographics).

    python manage.py seed_awareness            # add demo content (skips items that already exist)
    python manage.py seed_awareness --reset    # delete the demo items first, then add them again

Each item is linked to an existing department (Category) whose name contains one of its
keywords, e.g. "Family Law"; if none matches it is saved as General content.
The legal information is general guidance - have it reviewed by a lawyer before going live.
"""
import io
import textwrap

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db.models import Q

from adminapp.models import Article, Category, FAQ, Infographic


# ── Articles ──────────────────────────────────────────────────────────────────
ARTICLES = [
    {
        'title': 'How to Get Free Legal Aid',
        'keywords': ['legal aid', 'general'],
        'views': 142,
        'summary': 'Who is entitled to a free lawyer under the Legal Services Authorities Act, '
                   'and how to apply through your District Legal Services Authority.',
        'content': """\
Free legal aid means the government pays for your advocate, court fees and other case expenses. It is a legal right for people who cannot afford a lawyer, not a favour.

Who is eligible
Under Section 12 of the Legal Services Authorities Act, 1987, you can get free legal aid if you are:
- a woman or a child
- a member of a Scheduled Caste or Scheduled Tribe
- a person with a disability
- a victim of human trafficking or forced labour (begar)
- a victim of a mass disaster, ethnic violence, caste atrocity, flood, drought, earthquake or industrial disaster
- an industrial workman
- in custody, including a protective home, juvenile home or psychiatric hospital
- a person whose annual income is below the limit fixed by the State Government

The income limit is different in each state and changes over time, so confirm it with your local Legal Services Authority.

Where to apply
1. Visit the District Legal Services Authority (DLSA), usually located in the district court complex.
2. For cases in a taluk court, you can go to the Taluk Legal Services Committee.
3. You can also call the NALSA legal aid helpline 15100 for guidance.

What to bring
- A short written application explaining your problem (the DLSA staff can help you write it)
- Your ID proof
- Any papers related to your case, such as notices, FIR copies or agreements
- Proof that you belong to an eligible group, or an income certificate or affidavit if you are applying on income grounds

What happens next
The Legal Services Authority checks your application and, if you are eligible, assigns a panel advocate to your case at no cost to you. You can also use JusPal to file a Personal complaint, and an advocate will be assigned to guide you.""",
    },
    {
        'title': 'Protection from Domestic Violence: Your Rights',
        'keywords': ['family', 'women', 'domestic'],
        'views': 118,
        'summary': 'Domestic violence is not only physical abuse. Learn what the Protection of Women '
                   'from Domestic Violence Act, 2005 covers and the help you can get.',
        'content': """\
If you are in immediate danger, call 112 (emergency) or 181 (women helpline) first.

What counts as domestic violence
The Protection of Women from Domestic Violence Act, 2005 protects women from abuse by a husband, partner or his relatives. Domestic violence includes:
- Physical abuse: hitting, pushing, burning or any physical harm
- Sexual abuse
- Verbal and emotional abuse: insults, threats, humiliation, taunts about dowry or not having a child
- Economic abuse: taking away your salary, refusing money for basic needs, or forcing you out of the shared home

The help the law gives you
A Magistrate can order:
- a Protection Order, stopping the abuser from contacting or harming you
- a Residence Order, protecting your right to live in the shared household
- Monetary Relief, for expenses, medical costs and maintenance
- a Custody Order for your children
- Compensation for injuries and mental distress

How to get help
1. Contact the Protection Officer in your district. They help you record a Domestic Incident Report and file your case.
2. You can also approach the police, a registered service provider (NGO), or go directly to the Magistrate's court.
3. You are entitled to free legal aid as a woman. Contact your District Legal Services Authority.
4. File a Personal complaint in JusPal to get an advocate assigned to guide you.

Keep a record
If it is safe, keep photos of injuries, medical reports, messages and the names of people who saw the abuse. These help your case, but you can seek help even without them.""",
    },
    {
        'title': 'What to Do If You Are Falsely Accused',
        'keywords': ['criminal'],
        'views': 96,
        'summary': 'Facing a false complaint or a police notice? Stay calm, know your rights, '
                   'and take these steps to protect yourself.',
        'content': """\
Being accused of something you did not do is frightening, but the law gives you strong protections.

Your rights if you are arrested
- You have the right to know the grounds of your arrest.
- You must be produced before a Magistrate within 24 hours of arrest (Article 22 of the Constitution).
- You have the right to consult a lawyer of your choice.
- You have the right to free legal aid if you cannot afford a lawyer.
- A woman should not be arrested after sunset and before sunrise except in exceptional circumstances, and only by or in the presence of a woman officer.

Steps to take
1. Do not ignore a police notice. Read it carefully and note the date you have to appear.
2. Speak to an advocate before you go. Take the notice and any documents with you.
3. Collect your evidence: messages, emails, CCTV footage, bills, witness names, and anything that shows where you were.
4. If you fear arrest, your advocate can apply for anticipatory bail (Section 482 of the Bharatiya Nagarik Suraksha Sanhita, 2023, which replaced Section 438 of the CrPC).
5. Do not threaten or contact the person who complained. It can be used against you.
6. Never sign a statement you have not read or do not understand.

Getting help
File a Personal complaint in JusPal under Criminal Law, or contact your District Legal Services Authority for a free advocate.""",
    },
    {
        'title': 'How to File an FIR: A Step-by-Step Guide',
        'keywords': ['criminal', 'police'],
        'views': 87,
        'summary': 'An FIR is the first step for police to investigate a crime. Here is how to '
                   'register one, and what to do if the police refuse.',
        'content': """\
A First Information Report (FIR) is the written record police make when they receive information about a cognizable offence, a serious crime such as theft, assault or cheating, where police can investigate without court permission.

How to file an FIR
1. Go to the police station in the area where the crime happened. If that is not possible, any police station must register a Zero FIR and transfer it to the right station.
2. Tell the officer what happened: date, time, place, what happened, and who was involved, if you know.
3. The officer writes it down or types it. Read it fully before signing, or ask for it to be read to you.
4. Collect your free copy of the FIR. Note the FIR number and the police station.

You can also file an e-FIR online for some offences through the Kerala Police website or the Pol-App.

If the police refuse to register your FIR
- Send your complaint in writing to the Superintendent of Police (SP) of the district.
- If the SP does not act, you can apply to the Judicial Magistrate, who can direct the police to register and investigate.
- Keep copies of every complaint you send and the date you sent it.

Things to remember
- Registering an FIR is free.
- Giving false information in an FIR is a crime.
- You can file an FIR even if you do not know who committed the crime.""",
    },
    {
        'title': 'Consumer Rights: Getting Justice for Faulty Products and Services',
        'keywords': ['consumer'],
        'views': 64,
        'summary': 'Sold a defective product or a poor service? The Consumer Protection Act, 2019 '
                   'lets you claim a refund, replacement or compensation.',
        'content': """\
Under the Consumer Protection Act, 2019, you have the right to safe products, correct information, fair prices and a remedy when something goes wrong.

Common consumer complaints
- Defective products, such as a phone that stops working within warranty
- Deficient services, such as poor hospital, bank, insurance, courier or telecom service
- Overcharging above the printed MRP
- Misleading advertisements
- Online shopping problems: wrong item, no refund, fake products

Steps to take
1. First, complain to the seller or company in writing and keep a copy. Give them a reasonable time to respond.
2. Call the National Consumer Helpline at 1915. They often resolve problems without a case.
3. If that does not work, file a complaint with the Consumer Disputes Redressal Commission. You can file online through the e-Daakhil portal.

Which Commission
- District Commission: claims up to Rs 50 lakh
- State Commission: Rs 50 lakh to Rs 2 crore
- National Commission: above Rs 2 crore

Important
- File within 2 years of the problem.
- You do not need a lawyer. You can present your own case.
- Keep bills, warranty cards, screenshots and all communication with the seller.""",
    },
    {
        'title': 'Reporting Civic Problems in Your Area',
        'keywords': ['electric', 'municipal', 'public', 'civic', 'water', 'road'],
        'views': 53,
        'summary': 'Broken street lights, garbage, damaged roads or water problems? Here is how '
                   'to report them through JusPal so the right department can act.',
        'content': """\
Problems that affect your whole community, such as a broken street light, overflowing garbage, a damaged road or no drinking water, can be reported as a Social complaint in JusPal.

How to report
1. Open JusPal and choose File a Complaint, then Social.
2. Pick the department that matches the problem, for example Electrical for street lights.
3. Describe the problem clearly: what is wrong, since when, and how it affects people.
4. Share the exact location. The map pin helps the officer find it quickly.
5. Add a clear photo of the problem.

What happens next
- JusPal automatically sets a priority based on how serious the problem sounds, so urgent issues such as a live electric wire are handled first.
- The admin assigns an officer from the right department.
- The officer updates the status and uploads a proof-of-work photo when the problem is fixed.
- You can follow every update in the app.

Tips for a faster fix
- Report one problem per complaint.
- Mention any danger, such as exposed wires, deep potholes or contaminated water.
- If the problem is life-threatening, call 112 first.""",
    },
    {
        'title': 'Lost Money to Online Fraud? Act Within the First Hour',
        'keywords': ['cyber', 'criminal'],
        'views': 71,
        'summary': 'If you were cheated through UPI, OTP or online shopping fraud, reporting quickly '
                   'gives the best chance of stopping the money.',
        'content': """\
In cyber fraud, the first hour matters most. Banks can often freeze the money if it is reported quickly.

Do this immediately
1. Call the National Cyber Crime Helpline 1930.
2. Report the fraud online at cybercrime.gov.in.
3. Call your bank's customer care and ask them to block your card or account and report the fraudulent transaction.

Keep these details ready
- Transaction ID, date, time and amount
- The fraudster's phone number, UPI ID, website or social media profile
- Screenshots of messages, calls and payment pages

Common frauds to watch out for
- Calls pretending to be from your bank asking for OTP, PIN or card details
- Links saying your KYC has expired or your account will be blocked
- Fake job offers that ask for a registration fee
- Requests to scan a QR code to receive money (scanning a QR code is only for paying, never for receiving)
- Fake customer care numbers found through internet searches

Remember
No genuine bank or government office will ever ask for your OTP, PIN or password.""",
    },
]

# ── FAQs ──────────────────────────────────────────────────────────────────────
FAQS = [
    ('Is legal aid really free?',
     'Yes. If you are eligible, the Legal Services Authority pays for your advocate, court fees and other '
     'case expenses. You do not pay anything.', ['legal aid', 'general']),
    ('Who is eligible for free legal aid?',
     'Women, children, SC/ST members, persons with disabilities, victims of trafficking or disasters, '
     'industrial workmen, people in custody, and people whose income is below the limit set by the State '
     'Government. Confirm the current income limit with your District Legal Services Authority.',
     ['legal aid', 'general']),
    ('Where can I apply for free legal aid?',
     'At the District Legal Services Authority (DLSA), usually in the district court complex, or the Taluk '
     'Legal Services Committee. You can also call the NALSA helpline 15100.', ['legal aid', 'general']),
    ('Does it cost anything to file a complaint in JusPal?',
     'No. Filing and tracking complaints in JusPal is completely free.', ['general']),
    ('What is the difference between a Social and a Personal complaint?',
     'A Social complaint is about a public problem that affects the community, such as street lights, roads, '
     'water or garbage. It goes to a department officer. A Personal complaint is about your own legal matter, '
     'such as domestic violence, property or a false accusation. It goes to an advocate.', ['general']),
    ('How can I check the status of my complaint?',
     'Open My Complaints in the JusPal app. You will see the current status (Pending, In Progress, Resolved or '
     'Closed) and any remarks from the officer or advocate.', ['general']),
    ('Can a woman file a domestic violence case without a lawyer?',
     'Yes. She can contact the Protection Officer, who helps file the Domestic Incident Report and the case. '
     'She is also entitled to a free lawyer through the Legal Services Authority.',
     ['family', 'women', 'domestic']),
    ('Can my husband force me to leave our home?',
     'Under the Protection of Women from Domestic Violence Act, 2005, you have the right to live in the shared '
     'household. A Magistrate can pass a Residence Order to protect this right.', ['family', 'women', 'domestic']),
    ('What should I do if the police refuse to register my FIR?',
     'Send your complaint in writing to the Superintendent of Police. If there is still no action, you can '
     'apply to the Judicial Magistrate, who can direct the police to register it.', ['criminal', 'police']),
    ('What is a Zero FIR?',
     'An FIR that any police station must register, even if the crime happened outside its area. It is later '
     'transferred to the correct police station.', ['criminal', 'police']),
    ('What is anticipatory bail?',
     'Bail you can apply for in advance if you fear being arrested for a non-bailable offence. Your advocate '
     'applies to the Sessions Court or High Court.', ['criminal']),
    ('How long do I have to file a consumer complaint?',
     'Within 2 years from the date the problem happened. You can file online through the e-Daakhil portal, '
     'and you do not need a lawyer.', ['consumer']),
    ('I was cheated online. What should I do first?',
     'Call the Cyber Crime Helpline 1930 immediately and report at cybercrime.gov.in. Then call your bank to '
     'block the transaction. Reporting within the first hour gives the best chance of recovering money.',
     ['cyber', 'criminal']),
    ('Which helpline numbers should I save?',
     'Emergency 112, Women helpline 181, Child helpline 1098, Cyber crime 1930, NALSA legal aid 15100, '
     'National Consumer Helpline 1915.', ['general']),
    ('Can I use the JusPal chatbot for legal advice?',
     'The chatbot gives general legal information and helps you understand your options and eligibility. '
     'For advice on your specific case, file a Personal complaint so an advocate can guide you.', ['general']),
]

# ── Infographics (images are drawn below) ─────────────────────────────────────
INFOGRAPHICS = [
    {
        'title': 'Steps to File an FIR',
        'keywords': ['criminal', 'police'],
        'description': 'The four steps to register a First Information Report, and what to do if the police refuse.',
        'colors': ('#065f46', '#0d9488'),
        'points': [
            'Go to the police station where the crime happened (any station must register a Zero FIR)',
            'Describe what happened: date, time, place and people involved',
            'Read the FIR carefully before you sign it',
            'Collect your free copy and note the FIR number',
            'Police refused? Write to the SP, then the Judicial Magistrate',
        ],
    },
    {
        'title': 'Emergency Helplines',
        'keywords': ['general'],
        'description': 'Numbers to save in your phone. All calls are free.',
        'colors': ('#9a3412', '#d97706'),
        'points': [
            '112  -  Police, fire and ambulance emergency',
            '181  -  Women helpline',
            '1098  -  Child helpline',
            '1930  -  Cyber crime and online fraud',
            '15100  -  NALSA free legal aid',
            '1915  -  National Consumer Helpline',
        ],
    },
    {
        'title': 'Who Gets Free Legal Aid?',
        'keywords': ['legal aid', 'general'],
        'description': 'Groups entitled to free legal services under Section 12 of the Legal Services Authorities Act, 1987.',
        'colors': ('#1e3a8a', '#0d9488'),
        'points': [
            'Women and children',
            'SC / ST members',
            'Persons with disabilities',
            'Victims of trafficking, disasters or atrocities',
            'Industrial workmen and people in custody',
            'People with income below the State limit',
        ],
    },
]


# ── Drawing ───────────────────────────────────────────────────────────────────
FONT_CANDIDATES = {
    'bold': ['segoeuib.ttf', 'arialbd.ttf', 'DejaVuSans-Bold.ttf'],
    'regular': ['segoeui.ttf', 'arial.ttf', 'DejaVuSans.ttf'],
}


def _font(weight, size):
    from PIL import ImageFont
    for name in FONT_CANDIDATES[weight]:
        for path in (name, f'C:/Windows/Fonts/{name}', f'/usr/share/fonts/truetype/dejavu/{name}'):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default(size=size)


def _hex(color):
    color = color.lstrip('#')
    return tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))


def draw_infographic(title, points, colors):
    """A 1080x1350 portrait card: gradient header, numbered points, JusPal footer. Returns PNG bytes."""
    from PIL import Image, ImageDraw

    width, height = 1080, 1350
    top, bottom = _hex(colors[0]), _hex(colors[1])
    image = Image.new('RGB', (width, height))
    draw = ImageDraw.Draw(image)
    for y in range(height):  # vertical gradient
        t = y / height
        draw.line([(0, y), (width, y)], fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))

    # Header
    draw.text((80, 80), 'JUSPAL  ·  LEGAL AWARENESS', font=_font('bold', 30), fill=(255, 255, 255, 200))
    y = 140
    for line in textwrap.wrap(title, width=18):
        draw.text((80, y), line, font=_font('bold', 84), fill='white')
        y += 100

    # White card with the numbered points
    card_top = y + 40
    draw.rounded_rectangle([60, card_top, width - 60, height - 140], radius=36, fill='white')
    body_font, number_font = _font('regular', 40), _font('bold', 36)
    y = card_top + 60
    for number, point in enumerate(points, start=1):
        draw.ellipse([110, y - 4, 174, y + 60], fill=top)
        label = str(number)
        box = draw.textbbox((0, 0), label, font=number_font)
        draw.text((142 - (box[2] - box[0]) / 2, y + 28 - (box[3] - box[1]) / 2 - box[1] / 2),
                  label, font=number_font, fill='white')
        lines = textwrap.wrap(point, width=36)
        for i, line in enumerate(lines):
            draw.text((205, y + i * 50), line, font=body_font, fill=(30, 41, 59))
        y += max(len(lines), 1) * 50 + 46

    draw.text((80, height - 100), 'For guidance, file a complaint in the JusPal app.',
              font=_font('regular', 32), fill='white')

    buffer = io.BytesIO()
    image.save(buffer, format='PNG', optimize=True)
    return buffer.getvalue()


# ── Command ───────────────────────────────────────────────────────────────────
class Command(BaseCommand):
    help = "Load demo Legal Awareness content (articles, FAQs and infographics)."

    def add_arguments(self, parser):
        parser.add_argument('--reset', action='store_true',
                            help="Delete the demo items (matched by title/question) before adding them again.")

    def _category(self, keywords):
        for keyword in keywords:
            if keyword == 'general':
                return None
            match = Category.objects.filter(Q(name__icontains=keyword)).order_by('id').first()
            if match:
                return match
        return None

    def handle(self, *args, **options):
        if options['reset']:
            self._reset()

        created = {'articles': 0, 'faqs': 0, 'infographics': 0}

        for item in ARTICLES:
            if Article.objects.filter(title=item['title']).exists():
                continue
            Article.objects.create(
                title=item['title'], summary=item['summary'], content=item['content'],
                category=self._category(item['keywords']), views=item['views'], is_published=True,
            )
            created['articles'] += 1

        for order, (question, answer, keywords) in enumerate(FAQS, start=1):
            if FAQ.objects.filter(question=question).exists():
                continue
            FAQ.objects.create(question=question, answer=answer, order=order,
                               category=self._category(keywords), is_published=True)
            created['faqs'] += 1

        for item in INFOGRAPHICS:
            if Infographic.objects.filter(title=item['title']).exists():
                continue
            infographic = Infographic(title=item['title'], description=item['description'],
                                      category=self._category(item['keywords']), is_published=True)
            png = draw_infographic(item['title'], item['points'], item['colors'])
            infographic.image.save(f"{infographic.title.lower().replace(' ', '-').replace('?', '')}.png",
                                   ContentFile(png), save=False)
            infographic.save()
            created['infographics'] += 1

        self.stdout.write(self.style.SUCCESS(
            f"Demo awareness content added: {created['articles']} articles, {created['faqs']} FAQs, "
            f"{created['infographics']} infographics (existing items were skipped)."
        ))

    def _reset(self):
        Article.objects.filter(title__in=[a['title'] for a in ARTICLES]).delete()
        FAQ.objects.filter(question__in=[f[0] for f in FAQS]).delete()
        for infographic in Infographic.objects.filter(title__in=[i['title'] for i in INFOGRAPHICS]):
            if infographic.image:
                infographic.image.delete(save=False)
            infographic.delete()
        self.stdout.write("Removed existing demo awareness content.")
