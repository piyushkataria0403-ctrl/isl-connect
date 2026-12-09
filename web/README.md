# Tablet-friendly communication demo

From the repository root run `python -m http.server 8000 --bind 127.0.0.1` and open http://localhost:8000/web/ in a supported browser. Use HTTPS for deployment. Browser speech support varies. Camera preview is local; speech recognition may use external services. This is a text/speech communication aid, not sign translation. Test on actual tablets before deployment.

## Windows 11 quick test (no Python)

Download the repository ZIP from GitHub using Code > Download ZIP, extract all files, and open `web/device-test.html` in Edge or Chrome. Test camera, microphone and speaker individually, then open the communication demo using the link. Local file permissions and speech recognition support vary by browser. If blocked, use the localhost instructions above or an HTTPS deployment. No device recordings are saved or uploaded by the diagnostic page. Browser speech transcription in the communication demo may use an external service after consent.
