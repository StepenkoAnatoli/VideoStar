s.use_nodes = True
tree = s.node_tree
vl = s.view_layers[0]
vl.use_pass_normal = True
vl.use_pass_diffuse_color = True
vl.use_pass_glossy_color = True
raw = next(x for x in tree.nodes if x.type == "R_LAYERS")


def op(a, b, what):
    n = tree.nodes.new("CompositorNodeMixRGB")
    n.blend_type = what
    n.inputs[0].default_value = 1
    tree.links.new(a, n.inputs[1])
    if isinstance(b, tuple):
        n.inputs[2].default_value = b
    else:
        tree.links.new(b, n.inputs[2])
    return n.outputs[0]


for tag, src in [
    (
        "normal",
        op(
            op(raw.outputs["Normal"], (0.5, 0.5, 0.5, 1), "MULTIPLY"),
            (0.5, 0.5, 0.5, 1),
            "ADD",
        ),
    ),
    ("albedo", op(raw.outputs["DiffCol"], raw.outputs["GlossCol"], "ADD")),
]:
    n = tree.nodes.new("CompositorNodeOutputFile")
    n.base_path = str(out)
    n.format.file_format = "PNG"
    n.format.color_mode = "RGB"
    n.format.compression = 5
    n.file_slots[0].path = tag
    tree.links.new(src, n.inputs[0])
