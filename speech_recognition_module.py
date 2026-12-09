def listen(language="en-IN"):
    import speech_recognition as sr
    if input("Send microphone audio to Google's online recognition service? [y/N] ").strip().lower() != "y":
        return "Cancelled."
    recognizer = sr.Recognizer()
    try:
        with sr.Microphone() as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            print("Speak now.")
            audio = recognizer.listen(source, timeout=5, phrase_time_limit=10)
        return recognizer.recognize_google(audio, language=language)
    except sr.WaitTimeoutError:
        return "No speech detected."
    except sr.UnknownValueError:
        return "Speech not understood."
    except sr.RequestError:
        return "Online recognition unavailable."
    except (OSError, AttributeError):
        return "Microphone or audio dependency unavailable."
