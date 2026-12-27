"""Real text, stacked forms, joiners, and alternate spellings across fonts."""
from reportlab.pdfbase import indic

# A pipe separates two independently shaped lines. Preserve exact input spelling.
SAMPLES = [
    (indic.TELUGU, 'Telugu', 'SansTelugu SerifTelugu Mandali',
     'తెలుగు భాషలో అక్షరాల అందం|క్గా క్గ్ఘా క్చ్తి క్ష్మీ శ్రీ క్‍మ క్‌మ కై కై'),
    (indic.HINDI, 'Hindi', 'SansDevanagari SerifDevanagari Hind',
     'हिन्दी भाषा में शिक्षा और विज्ञान|क्ष त्र ज्ञ श्र स्त्री क्‍ष क्‌ष क़ क़'),
    (indic.MARATHI, 'Marathi', 'SansDevanagari',
     'मराठी भाषा आणि संस्कृती|महाराष्ट्र शिक्षण स्वातंत्र्य ज्ञान'),
    (indic.NEPALI, 'Nepali', 'SansDevanagari',
     'नेपाली भाषा र साहित्य|काठमाडौं विद्यार्थी शिक्षा राष्ट्रिय'),
    (indic.SANSKRIT, 'Sanskrit', 'SansDevanagari',
     'सर्वे भवन्तु सुखिनः|संस्कृतम् क्षेत्रम् प्रज्ञा श्रीः'),
    (indic.BENGALI, 'Bengali', 'SansBengali SerifBengali',
     'বাংলা ভাষা ও সাহিত্য|শিক্ষা বিজ্ঞান সূর্য সৃষ্টি কর্ম ক্ষি কো কো'),
    (indic.ASSAMESE, 'Assamese', 'SansBengali',
     'অসমীয়া ভাষা আৰু সাহিত্য|অসমৰ বিদ্যালয় শিক্ষা বিজ্ঞান'),
    (indic.PUNJABI, 'Punjabi', 'SansGurmukhi',
     'ਪੰਜਾਬੀ ਭਾਸ਼ਾ ਅਤੇ ਸਿੱਖਿਆ|ਪ੍ਰੇਮ ਸ੍ਰੀ ਕ੍ਰਾਂਤੀ ਵਿਦਿਆਰਥੀ'),
    (indic.GUJARATI, 'Gujarati', 'SansGujarati SerifGujarati',
     'ગુજરાતી ભાષા અને સાહિત્ય|શિક્ષણ જ્ઞાન સંસ્કૃતિ સ્વતંત્રતા'),
    (indic.ODIA, 'Odia', 'SansOriya',
     'ଓଡ଼ିଆ ଭାଷା ଓ ସାହିତ୍ୟ|ଶିକ୍ଷା ଜ୍ଞାନ ସୂର୍ଯ୍ୟ ଶ୍ରୀ'),
    (indic.TAMIL, 'Tamil', 'SansTamil SerifTamil',
     'தமிழ் மொழியும் இலக்கியமும்|கல்வி அறிவியல் ஸ்ரீ க்ஷேத்திரம் கொ கொ'),
    (indic.KANNADA, 'Kannada', 'SansKannada SerifKannada',
     'ಕನ್ನಡ ಭಾಷೆ ಮತ್ತು ಸಾಹಿತ್ಯ|ಶಿಕ್ಷಣ ಜ್ಞಾನ ವಿದ್ಯಾರ್ಥಿ ಶ್ರೀ ಕ್ಷೇತ್ರ'),
    (indic.MALAYALAM, 'Malayalam', 'SansMalayalam SerifMalayalam',
     'മലയാള ഭാഷയും സാഹിത്യവും|വിദ്യാഭ്യാസം ക്ഷമ ശ്രീ നദികൾ ൽ ല്‍'),
    (indic.SINHALA, 'Sinhala', 'SansSinhala SerifSinhala',
     'ශ්‍රී ලංකාව සිංහල භාෂාව|ක්‍රමය ප්‍රශ්නය අධ්‍යාපනය විද්‍යාව'),
    (indic.KHMER, 'Khmer', 'SansKhmer SerifKhmer',
     'ភាសាខ្មែរ ប្រទេសកម្ពុជា|ស្ត្រី សាលារៀន សិស្ស សៀវភៅ'),
    (indic.MYANMAR, 'Myanmar', 'SansMyanmar SerifMyanmar',
     'မြန်မာ ဘာသာ စာအုပ်|မင်္ဂလာပါ ပညာရေး ကျောင်း ကျောင်းသား'),
    (indic.THAI, 'Thai', 'SansThai SerifThai',
     'ภาษาไทย โรงเรียน นักเรียน|น้ำ นํ้า เก้าอี้ เชียงใหม่ หนังสือ'),
    (indic.LAO, 'Lao', 'SansLao SerifLao',
     'ພາສາລາວ ປະເທດລາວ|ນ້ຳ ໂຮງຮຽນ ນັກຮຽນ ສະບາຍດີ'),
    (indic.TIBETAN, 'Tibetan', 'SerifTibetan',
     'བོད་ཡིག བོད་སྐད་|བཀྲ་ཤིས་བདེ་ལེགས། སློབ་གྲྭ་ རྒྱལ་'),
    (indic.BALINESE, 'Balinese', 'SansBalinese',
     'ᬩᬲᬩᬮᬶ ᬅᬓ᭄ᬱᬭᬩᬮᬶ|ᬓ᭄ᬭ ᬲ᭄ᬢ᭄ᬭᬶ ᬓᬶ ᬓᬸ ᬓᬾ'),
    (indic.JAVANESE, 'Javanese', 'SansJavanese',
     'ꦧꦱꦗꦮ ꦲꦏ꧀ꦱꦫꦗꦮ|ꦏꦿ ꦱ꧀ꦠꦿꦶ ꦏꦶ ꦏꦸ ꦏꦺ'),
    (indic.BRAHMI, 'Historic Brahmi', 'SansBrahmi',
     '𑀓 𑀓𑀸 𑀓𑀺 𑀓𑀻 𑀓𑀼 𑀓𑀽 𑀓𑁂 𑀓𑁄|𑀓𑁆𑀕 𑀓𑁆𑀱 𑀲𑁆𑀢 𑀩𑁆𑀭𑀸𑀳𑁆𑀫𑀻'),
]


def samples():
    for profile, label, families, text in SAMPLES:
        for family in families.split():
            prefix = 'Noto' if family.startswith(('Sans', 'Serif')) else ''
            yield profile, label, prefix + family, text.split('|')
