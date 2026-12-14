"""Create a linked OTIO edit with four picture cuts and a separate stereo track."""

import opentimelineio as ot
from pathlib import Path


def export(name, script, media):
    timeline = ot.schema.Timeline(name=name)
    rate = 24

    def span(start, n):
        return ot.opentime.TimeRange(
            ot.opentime.RationalTime(start, rate), ot.opentime.RationalTime(n, rate)
        )

    cuts = [0, 69, 134, 190, 288]
    for kind in ["Video", "Audio"]:
        track = ot.schema.Track(name=kind, kind=kind)
        timeline.tracks.append(track)
        for j in range(4 if kind == "Video" else 1):
            reference = ot.schema.ExternalReference(
                target_url=media, available_range=span(0, 288)
            )
            clip = ot.schema.Clip(
                name=f"Shot {j + 1}" if kind == "Video" else "Stereo mix",
                media_reference=reference,
                source_range=span(
                    cuts[j], cuts[j + 1] - cuts[j] if kind == "Video" else 288
                ),
            )
            if kind == "Video":
                clip.metadata["spoken"] = " ".join(
                    line
                    for at, _, line in script["lines"]
                    if cuts[j] / 24 <= at < cuts[j + 1] / 24
                )
            track.append(clip)
    path = name + ".otio"
    ot.adapters.write_to_file(timeline, path)
    check = ot.adapters.read_from_file(path)
    assert len(check.tracks[0]) == 4 and check.duration().to_seconds() == 12


if __name__ == "__main__":
    import json, sys

    items = json.loads(Path("scripts.json").read_text())
    for pair in sys.argv[1:]:
        name = target = pair
        export(target, items[name], target + "-V32.mp4")
