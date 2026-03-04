"""
Server-side voice recognition for Titu AI.
Uses SpeechRecognition library with the microphone.
"""
import speech_recognition as sr


def listen_from_mic(timeout: int = 5, phrase_limit: int = 8) -> dict:
    """Listen from the microphone and return recognized text.

    Returns: {"success": bool, "text": str, "error": str}
    """
    recognizer = sr.Recognizer()
    recognizer.pause_threshold = 1
    recognizer.energy_threshold = 300

    try:
        with sr.Microphone() as source:
            # Brief ambient noise adjustment
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            print("  🎤 Listening...")
            audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_limit)

        print("  🔍 Recognizing...")
        text = recognizer.recognize_google(audio, language="en-in")
        print(f"  ✓ Heard: {text}")
        return {"success": True, "text": text, "error": ""}

    except sr.WaitTimeoutError:
        return {"success": False, "text": "", "error": "Didn't hear anything. Try speaking louder!"}
    except sr.UnknownValueError:
        return {"success": False, "text": "", "error": "Couldn't understand that. Try again, buddy!"}
    except sr.RequestError as e:
        return {"success": False, "text": "", "error": f"Speech service error: {e}"}
    except Exception as e:
        return {"success": False, "text": "", "error": f"Mic error: {e}"}
