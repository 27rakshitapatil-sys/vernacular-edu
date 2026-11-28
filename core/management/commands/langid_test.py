from django.core.management.base import BaseCommand

from core.services.translate import detect_lang

SAMPLES = [
    # English
    ("en", "Plants make their own food using sunlight."),
    ("en", "The sun rises in the east every morning."),
    ("en", "Seven plus five is equal to twelve."),
    # Kannada
    ("kn", "ಸಸ್ಯಗಳು ಸೂರ್ಯನ ಬೆಳಕಿನಿಂದ ಆಹಾರ ತಯಾರಿಸುತ್ತವೆ."),
    ("kn", "ಸೂರ್ಯ ಪೂರ್ವದಲ್ಲಿ ಉದಯಿಸುತ್ತಾನೆ."),
    ("kn", "ನಮ್ಮ ಶಾಲೆಯಲ್ಲಿ ಮಕ್ಕಳು ಕನ್ನಡ ಕಲಿಯುತ್ತಾರೆ."),
    # Hindi
    ("hi", "पौधे सूर्य की रोशनी से अपना भोजन बनाते हैं।"),
    ("hi", "सूरज हर सुबह पूर्व दिशा में उगता है।"),
    ("hi", "सात और पाँच मिलकर बारह होते हैं।"),
    # Marathi
    ("mr", "प्रकाशसंश्लेषण ही अशी प्रक्रिया आहे ज्यात झाडे अन्न बनवतात."),
    ("mr", "सूर्य पूर्वेला उगवतो आणि पश्चिमेला मावळतो."),
    ("mr", "झाडे सूर्यप्रकाशापासून अन्न तयार करतात."),
    # Tamil
    ("ta", "தாவரங்கள் சூரிய ஒளியில் உணவு தயாரிக்கின்றன."),
    ("ta", "சூரியன் கிழக்கில் உதிக்கிறது."),
    ("ta", "எங்கள் பள்ளியில் குழந்தைகள் தமிழ் கற்கிறார்கள்."),
    # Telugu
    ("te", "మొక్కలు సూర్యకాంతితో ఆహారం తయారు చేస్తాయి."),
    ("te", "సూర్యుడు తూర్పున ఉదయిస్తాడు."),
    ("te", "మా పాఠశాలలో పిల్లలు తెలుగు నేర్చుకుంటారు."),
]


class Command(BaseCommand):
    help = "Test language identification accuracy on sample sentences"

    def handle(self, *args, **opts):
        total = correct = 0
        per_lang = {}
        wrong = []
        for expected, text in SAMPLES:
            got = detect_lang(text)
            ok = got == expected
            total += 1
            correct += ok
            c, n = per_lang.get(expected, (0, 0))
            per_lang[expected] = (c + ok, n + 1)
            if not ok:
                wrong.append((expected, got, text))

        self.stdout.write(f"{'Language':<10}{'Correct':>8}{'Total':>7}")
        for lang, (c, n) in per_lang.items():
            self.stdout.write(f"{lang:<10}{c:>8}{n:>7}")
        self.stdout.write(f"\nOverall accuracy: {correct}/{total} = {100 * correct / total:.1f}%")
        for expected, got, text in wrong:
            self.stdout.write(f"WRONG: expected {expected}, got {got}: {text}")