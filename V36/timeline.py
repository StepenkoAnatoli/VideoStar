"""Create a linked OTIO edit with variable picture cuts and a separate stereo track."""

import opentimelineio as ot
from pathlib import Path


def export(name, script, media):
    timeline = ot.schema.Timeline(name=name)
    rate = 24

    def span(start, n):
        return ot.opentime.TimeRange(
            ot.opentime.RationalTime(start, rate), ot.opentime.RationalTime(n, rate)
        )

    from math import ceil

    cuts = [ceil(t * 24) for t in script["cuts"]] + [384]
    for kind in ["Video", "Audio"]:
        track = ot.schema.Track(name=kind, kind=kind)
        timeline.tracks.append(track)
        for j in range(len(cuts) - 1 if kind == "Video" else 1):
            reference = ot.schema.ExternalReference(
                target_url=media, available_range=span(0, 384)
            )
            clip = ot.schema.Clip(
                name=f"Shot {j + 1}" if kind == "Video" else "Stereo mix",
                media_reference=reference,
                source_range=span(
                    cuts[j], cuts[j + 1] - cuts[j] if kind == "Video" else 384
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
    assert len(check.tracks[0]) == len(cuts) - 1 and check.duration().to_seconds() == 16


if __name__ == "__main__":
    import json, sys

    items = json.loads(Path("scripts.json").read_text())
    for pair in sys.argv[1:]:
        name = target = pair
        export(target, items[name], target + "-V36.mp4")
