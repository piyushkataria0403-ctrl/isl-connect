# Local speech pilot

Extract to Downloads\ISL-Speech. Use the existing speech environment in PowerShell.

```powershell
$python = "$HOME\Downloads\isl-connect-main (3)\isl-connect-main\.venv-speech\Scripts\python.exe"
& $python -I -B "$HOME\Downloads\ISL-Speech\local_speech.py"
```

Open the printed loopback URL in Chrome. Allow the microphone for this session.
Read a short non-sensitive sentence and press Stop. First use loads the selected
model. Review and edit the draft. Clear before recording again. Close the tab
and press Ctrl+C in PowerShell to end the server. Do not expose or proxy it.

Use trusted existing model directories. Override defaults with --english and
--hindi followed by local directories. No downloads or installation are requested.
Check once with networking disconnected. Test the three modes, silence,
a natural double word, and tab hiding while recording. Confirm microphone release.
Test the phrase मेरे बधिर दोस्त को टिकट की जानकारी लिखकर दीजिए and check
बधिर manually. Warnings cannot detect omissions or guarantee correctness.

## Decision log

The 30-clip pilot favoured Collabora for Hindi and mixed speech and Small
for English. Hints increased Collabora errors. Keep beam one, VAD and no
hints. Use automatic detection only on mixed speech to match the pilot.
One model is retained at a time to limit memory. Language switching reloads it.

Short repeated phrases (four copies) and repeated character groups (six)
receive review warnings without deletion. These are provisional heuristics.
The page never submits a message to history. It uses a single turn per request,
not streaming. Hiding during capture cancels it. An already submitted request
can finish. Browser recording stops after a nominal 20 seconds. The server
caps input at 30 seconds of mono signed little-endian 16 kHz PCM and rejects
drafts above 4000 characters. It does not save recordings or transcripts.

The server binds to an ephemeral IPv4 loopback port, checks Host and Origin,
and serves only the test page and its script. It trusts other local processes.
Origin checks do not authenticate local software. Use on a trusted single-user
machine. Keep browser translation, external writing extensions and sync off
for sensitive tests. This test page is separate from V5.
