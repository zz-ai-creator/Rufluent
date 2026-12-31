// Compare browser frames with one another before exposing any reference to native tests.
const crypto=require('node:crypto')
const fs=require('node:fs')
const root='../../target/rust/frames'
const digest=bytes=>crypto.createHash('sha256').update(bytes).digest('hex')
async function settle(page){
  await page.evaluate(async()=>{
    await document.fonts.ready
    const active=document.getAnimations().filter(a=>a.effect?.getTiming().iterations!==Infinity)
    await Promise.allSettled(active.map(a=>a.finished))
    await new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done())))
  })
}
async function capture(page,path,{frozen=false,store=root,caret="hide",virtualClock=false}={}){
  fs.mkdirSync(store,{recursive:true})
  if(frozen){
    await page.evaluate(async()=>{
      await document.fonts.ready
      if(document.getAnimations().some(a=>!['paused','finished'].includes(a.playState)))
        throw Error('Unfrozen animation in reference')
    })
  }else await settle(page)
  const hashes=[]
  let bytes
  for(let index=1;index<=5;index++){
    if(virtualClock) await page.clock.runFor(16)
    else await page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done()))))
    bytes=await page.screenshot({caret})
    const hash=digest(bytes)
    hashes.push(hash)
    const frame=store+'/'+hash+'.png'
    if(!fs.existsSync(frame)) fs.writeFileSync(frame,bytes)
    if(digest(fs.readFileSync(frame))!==hash) throw Error('Frame store corrupted')
  }
  const record={sample:path.split('/').at(-1),scale:await page.evaluate(()=>devicePixelRatio),hashes}
  fs.appendFileSync(store+'/attempts.jsonl',JSON.stringify(record)+'\n')
  if(new Set(hashes).size!==1) throw Error('Unstable Web capture: '+JSON.stringify(record))
  fs.writeFileSync(path,bytes)
  return hashes
}
module.exports={capture,settle}
