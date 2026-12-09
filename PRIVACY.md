# Prototype privacy

Camera landmark processing in the Python prototype is local. The collection labs save numerical landmarks or wrist trajectories to local JSON files; these may still be sensitive. Do not commit them or collect other people's data without informed consent.

Speech recognition may send audio to an external provider after user consent. Browser speech services may also use remote processing depending on the browser. Do not use confidential conversations for testing. No claim of fully offline operation is made.

Stop camera and microphone access when finished. Delete local sample files when no longer needed. Future deployments require a separate privacy review, retention policy and consent flow.
