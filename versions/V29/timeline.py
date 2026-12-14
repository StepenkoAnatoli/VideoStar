"""Create a linked OTIO edit with six picture cuts and a separate stereo track."""

import opentimelineio as ot
from pathlib import Path


def export(name, script, media):
    timeline = ot.schema.Timeline(name=name)
    rate = 24

    def span(start, n):
        return ot.opentime.TimeRange(
            ot.opentime.RationalTime(start, rate), ot.opentime.RationalTime(n, rate)
        )

    for kind in ["Video", "Audio"]:
        track = ot.schema.Track(name=kind, kind=kind)
        timeline.tracks.append(track)
        for j in range(6 if kind == "Video" else 1):
            reference = ot.schema.ExternalReference(
                target_url=media, available_range=span(0, 576)
            )
            clip = ot.schema.Clip(
                name=script["titles"][j] if kind == "Video" else "Stereo mix",
                media_reference=reference,
                source_range=span(j * 96, 96 if kind == "Video" else 576),
            )
            if kind == "Video":
                clip.metadata["spoken"] = script["lines"][j][1]
            track.append(clip)
    path = name + ".otio"
    ot.adapters.write_to_file(timeline, path)
    check = ot.adapters.read_from_file(path)
    assert len(check.tracks[0]) == 6 and check.duration().to_seconds() == 24


if __name__ == "__main__":
    import json, sys

    items = json.loads(Path("scripts.json").read_text())
    for pair in sys.argv[1:]:
        name, target = pair.split("=")
        export(target, items[name], target + "-V29.mp4")
