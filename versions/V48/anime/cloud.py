"""The anime section's engine: a painter (FLUX.2 klein 4B) and an animator (AnimeGen I2V), both free models under the
Apache 2.0 licence, run on a graphics card that is rented by the second. `modal deploy anime/cloud.py`, once `fetch` has
put the models into the store. VIDEOSTAR_IMAGE: the id of an image built from the Dockerfile beside this file (none: it is built)."""
import modal,os
HERE=os.path.dirname(os.path.abspath(__file__)); I=os.environ.get('VIDEOSTAR_IMAGE'); IMAGE=modal.Image.from_id(I) if I else modal.Image.from_dockerfile(os.path.join(HERE,'Dockerfile')) if modal.is_local() else modal.Image.debian_slim()
app=modal.App('videostar-anime'); M=modal.Volume.from_name('videostar-models',create_if_missing=True); V=modal.Volume.from_name('videostar',create_if_missing=True)
MODELS=(('aidealab/AnimeGen-I2V',['transformer/*','transformer_2/*'],'animegen'),('Wan-AI/Wan2.2-I2V-A14B-Diffusers',['vae/*','text_encoder/*','tokenizer/*','scheduler/*','model_index.json'],'wan22'),
 ('lightx2v/Wan2.2-Lightning',['Wan2.2-I2V-A14B-4steps-lora-rank64-Seko-V1/*'],'lightning'),('black-forest-labs/FLUX.2-klein-4B',['*.json','*/*','LICENSE*'],'klein'))
@app.function(image=IMAGE,volumes={'/m':M},cpu=4,memory=8192,timeout=3600,restrict_modal_access=True)
def fetch():
    """Once: the models, 88 GB, into the store."""
    from huggingface_hub import snapshot_download
    for repo,allow,to in MODELS: snapshot_download(repo,allow_patterns=allow,local_dir='/m/'+to); M.commit()
kw=dict(image=IMAGE,volumes={'/m':M,'/v':V},restrict_modal_access=True,scaledown_window=60,timeout=1500,max_containers=1)
@app.cls(gpu='L40S',cpu=4,memory=32768,**kw)
class Draw:
    @modal.enter()
    def up(s):
        import torch; from diffusers import Flux2KleinPipeline
        s.p=Flux2KleinPipeline.from_pretrained('/m/klein',torch_dtype=torch.bfloat16).to('cuda')
    @modal.method()
    def draw(s,jobs):
        """jobs: [{out, prompt, refs:[path in the volume], size:[w,h], seed}]"""
        import torch,time,os; from PIL import Image; V.reload(); R=[]
        for j in jobs:
            t=time.time(); refs=[Image.open('/v/'+r).convert('RGB') for r in j.get('refs',[])]; w,h=j.get('size',(1280,720))
            i=s.p(prompt=j['prompt'],image=refs or None,width=w,height=h,num_inference_steps=j.get('steps',4),guidance_scale=1.0,generator=torch.Generator('cuda').manual_seed(j.get('seed',1))).images[0]; o='/v/'+j['out']; os.makedirs(os.path.dirname(o),exist_ok=True); i.save(o); R.append((j['out'],round(time.time()-t,1)))
        V.commit(); return R
@app.cls(gpu='A100-80GB',cpu=4,memory=65536,**kw)
class Animate:
    @modal.enter()
    def up(s):
        import torch,time; from diffusers import WanImageToVideoPipeline,AutoencoderKLWan,WanTransformer3DModel,FlowMatchEulerDiscreteScheduler; t=time.time()
        a=WanTransformer3DModel.from_pretrained('/m/animegen',subfolder='transformer',torch_dtype=torch.bfloat16); b=WanTransformer3DModel.from_pretrained('/m/animegen',subfolder='transformer_2',torch_dtype=torch.bfloat16); v=AutoencoderKLWan.from_pretrained('/m/wan22',subfolder='vae',torch_dtype=torch.float32)
        s.p=WanImageToVideoPipeline.from_pretrained('/m/wan22',transformer=a,transformer_2=b,vae=v,torch_dtype=torch.bfloat16); L='/m/lightning/Wan2.2-I2V-A14B-4steps-lora-rank64-Seko-V1'
        s.p.load_lora_weights(L,weight_name='high_noise_model.safetensors',adapter_name='h'); s.p.load_lora_weights(L,weight_name='low_noise_model.safetensors',adapter_name='l',load_into_transformer_2=True); s.p.set_adapters(['h','l'],adapter_weights=[1.,1.]); s.p.fuse_lora(adapter_names=['h'],lora_scale=1.,components=['transformer']); s.p.fuse_lora(adapter_names=['l'],lora_scale=1.,components=['transformer_2']); s.p.unload_lora_weights()
        s.p.scheduler=FlowMatchEulerDiscreteScheduler.from_config(s.p.scheduler.config,shift=3.0); s.p.transformer.to('cuda'); s.p.transformer_2.to('cuda'); s.p.vae.to('cuda'); s.p.vae.enable_tiling()
        def alone(f):                                                    # reading and developing pictures needs the memory of one of the two painters
            def g(*a,**k):
                s.p.transformer.to('cpu'); torch.cuda.empty_cache()
                try: return f(*a,**k)
                finally: torch.cuda.empty_cache(); s.p.transformer.to('cuda')
            return g
        s.p.vae.decode=alone(s.p.vae.decode); s.p.vae.encode=alone(s.p.vae.encode); s.t=round(time.time()-t); print('loaded in',s.t)
    @modal.method()
    def move(s,jobs):
        """jobs: [{out (.mp4), first, last (or none), prompt, frames (4n+1), size, seed}] -> 16 pictures a second"""
        import torch,time,os,gc,imageio,numpy as np; from PIL import Image; V.reload(); R=[]; gc.collect(); torch.cuda.empty_cache()
        s.p.text_encoder.to('cuda'); E=[s.p.encode_prompt(prompt='Japanese anime style, '+j['prompt'],do_classifier_free_guidance=False,device='cuda')[0].to(torch.bfloat16) for j in jobs]; s.p.text_encoder.to('cpu'); torch.cuda.empty_cache()   # the words are read once, then the reader makes room for the pictures
        for j,e in zip(jobs,E):
            t=time.time(); w,h=j.get('size',(832,480)); g=lambda p:Image.open('/v/'+p).convert('RGB').resize((w,h),Image.LANCZOS); k={}
            if j.get('last'): k['last_image']=g(j['last'])
            f=s.p(image=g(j['first']),prompt_embeds=e,width=w,height=h,num_frames=j.get('frames',33),guidance_scale=1.0,num_inference_steps=j.get('steps',4),generator=torch.Generator('cuda').manual_seed(j.get('seed',1)),output_type='np',**k).frames[0]; o='/v/'+j['out']; os.makedirs(os.path.dirname(o),exist_ok=True)
            with imageio.get_writer(o,fps=16,codec='libx264',output_params=['-crf','10','-pix_fmt','yuv420p'],macro_block_size=None) as wr:
                for x in f: wr.append_data((np.clip(x,0,1)*255).astype(np.uint8))
            V.commit(); torch.cuda.empty_cache(); R.append((j['out'],round(time.time()-t,1)))
        return s.t,R
