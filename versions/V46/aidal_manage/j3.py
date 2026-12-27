import json
K="Keep everything else exactly as it is: the same people, the same faces, the same poses, the same places, the same light and the same camera. No text."
J=[("s6_fix","s6_1","The same photo with one repair: the woman on the right has clean bare natural skin on her whole arm and elbow, and the customer in front on the left has a simple short sleeve t-shirt and a clean bare forearm and elbow. "+K),
("s1_c","s1_1","The same photo, only his eyes are fully closed in the middle of a blink, both upper eyelids are down. "+K),
("own_c","own1","The same photo, only his eyes are fully closed in the middle of a blink, both upper eyelids are down. "+K),
("s6_c","s6_1","The same photo, only the eyes of the man in the middle are fully closed in the middle of a blink, both his upper eyelids are down, he keeps smiling. "+K)]
json.dump([{"out":f"/home/claude/x/biz/pic/{o}.png","prompt":p,"w":768,"h":1344,"seed":4,"steps":4,"refs":[f"/home/claude/x/biz/pic/{r}.png"]} for o,r,p in J],open('j3.json','w'))
