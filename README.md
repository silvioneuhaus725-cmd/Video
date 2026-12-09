# warum.eigentlichnicht – automatischer Kurzvideo-Kanal

Erstellt täglich ein Kurzvideo im Format „Warum eigentlich …?“ und plant es über Metricool
auf TikTok (@warum.eigentlichnicht) und YouTube Shorts ein.

- `content/scripts.json` – geprüfte Skripte (Fakten), eins pro Video
- `content/state.json` – welche Skripte schon gepostet wurden
- `pipeline/make_video.py` – rendert ein Video (1080x1920, Stimme + animierte Untertitel)
- `setup.sh` – installiert die kostenlose Stimme: Chatterbox Multilingual (MIT), geklont aus echten
  Thorsten-Voice-Aufnahmen (CC-BY 4.0), tiefer gelegt. Alte Stimme: `TTS_ENGINE=piper`

```bash
./setup.sh
python3 pipeline/make_video.py --next        # nächstes Video nach output/
```
