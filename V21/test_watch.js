// Exercise the local screening logic with media events and a minimal DOM double.
const vm=require('node:vm'),assert=require('node:assert/strict')
const src=require('node:fs').readFileSync('watch.html','utf8').split('<script>')[1].split('</script>')[0]
async function run(arm,early){
 const selects=[], node=()=>({style:{},add(){},append(){},insertBefore(){},click(){},pause(){},async play(){}})
 const el={video:node(),form:node(),'#start':node(),'#info':node(),'#save':node()}
 const doc={querySelector:k=>el[k],createElement:k=>{let n=node();if(k==='select')selects.push(n);return n}}
 let result
 const host={location:{hash:'#0123456789abcdef-'+arm},document:doc,Option:class{},FormData:class extends Array{},Blob,URL:{createObjectURL(b){result=b}}}
 vm.runInNewContext(src,host)
 const v=el.video,btn=el['#start']
 assert.equal(v.muted,arm.endsWith('m'))
 for(const name of arm.length===2?arm:[arm.slice(0,2)]){
    assert.ok(v.src.endsWith(arm.length===2?name+'.wav':'V'+name+'.mp4'))
    v.oncanplay();await btn.onclick()
    v.currentTime=early?5:15
    if(early)await btn.onclick();else v.onended()
 }
 assert.deepEqual(selects.map(s=>s.name),arm.length===2?['choice','reason']:['max','paid','cause','end'])
 el.form.onsubmit({preventDefault(){}})
 const row=JSON.parse(await result.text())
 assert.equal(row.arm,arm)
 if(arm.length===3)assert.equal(row.ended,!early)
}
Promise.all(['20m','20s','21m','21s','AB','BA'].map(k=>run(k,k.endsWith('m')))).then(()=>console.log('Six simulated flows passed'))
