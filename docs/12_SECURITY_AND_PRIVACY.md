# Security and Privacy

Use local processing; synthetic/staged/consented media; avoid capturing others/sensitive areas without permission; no face recognition/identity; alert is not proof; minimise data and support deletion if implemented.

Threat controls: malformed/oversized media—limits and safe decode; traversal/overwrite—generated paths contained; disk exhaustion—limits/graceful stop; footage in Git—ignore/review; SQL injection—parameterised queries; secrets—never commit; camera—explicit user action; dependencies—minimal/reviewed/pinned.

The optional camera feature uses a camera attached to the machine running
Streamlit; it is not browser-camera access. Opening the Live monitor or selecting
a device index does not open the camera. Capture starts only on **Start
monitoring**. Camera frames are held in memory, not saved as a continuous
stream. Detected-event clips, event metadata and the app's local event log are
written to local storage. Stop or navigating away requests cancellation and
resource cleanup. No camera footage is uploaded by this feature. Use it only
with an appropriate consented camera and avoid capturing people or sensitive
areas without permission.

Never commit CCTV, clips, DB, secrets or sensitive logs. Research authoritative UK privacy guidance and cite exact pages; no legal guarantees. Test upload limits, path containment, overwrite, SQL, camera activation, cleanup and Git hygiene.
