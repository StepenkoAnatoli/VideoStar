import json
LOOK="Photorealistic film still from a premium commercial, shot on a large format cinema camera with a 35mm lens, natural skin texture, soft early morning sunlight coming through the big shop window from the left, warm honey light and deep soft shadows, fine dust in the light, rich but natural colours. No text, no letters, no signs."
MAN="a man of about 40 with short dark brown hair with a little grey at the temples, a short trimmed beard, kind tired eyes, wearing a dark green linen shirt with rolled up sleeves and a tan canvas apron"
SHOP="a beautiful small shop with a long solid oak counter, tall wooden shelves full of plain ceramic bowls, cups and vases, hanging brass lamps and a big window to the street"
J=[("own1",f"{MAN}, standing behind the counter of his own shop, seen from the front from the waist up, both hands resting flat on the oak counter, looking calmly toward the camera, {SHOP}. {LOOK}",11),
("own2",f"{MAN}, standing behind the counter of his own shop, seen from the front from the waist up, both hands resting flat on the oak counter, looking calmly toward the camera, {SHOP}. {LOOK}",12)]
json.dump([{"out":f"/home/claude/x/biz/pic/{n}.png","prompt":p,"w":768,"h":1344,"seed":s,"steps":4,"refs":[]} for n,p,s in J],open('j1.json','w'))
