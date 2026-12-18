const fs = require('node:fs')
const assert = require('node:assert/strict')
const { chromium } = require('playwright-core')
const { capture, settle } = require('./stable.cjs')
const root = '../../target/switch'
const web = JSON.parse(fs.readFileSync(root+'/reference.json'))
const code = require('esbuild').buildSync({entryPoints:['switch.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text

async function run(){
  const store = fs.mkdtempSync(root+'/frozen-')
  const browser = await chromium.launch({channel:'chrome',headless:true})
  const frames = {}
  try{
    assert.equal(browser.version(),web.browser)
    assert.equal(web.version,'9.75.0')
    for(const [key,tracks] of Object.entries(web.motion)){
      const [scheme,scale] = key.split('-')
      for(const preference of ['no-preference','reduce']){
        const page = await browser.newPage({viewport:{width:240,height:240},deviceScaleFactor:Number(scale),reducedMotion:preference})
        await page.setContent('<body style="margin:0"><main></main></body>')
        await page.evaluate(value=>window.scheme=value,scheme)
        await page.addScriptTag({content:code})
        await page.waitForSelector('.fui-Switch')
        await settle(page)
        for(const checked of [true,false]){
          await page.evaluate(checked=>{
            window.tracks = [0,4].map(index=>{
              const row = document.querySelectorAll('.fui-Switch')[index]
              const el = row.querySelector('.fui-Switch__indicator')
              const thumb = el.firstElementChild
              const start = thumb.getBoundingClientRect().x
              const input = row.querySelector('input')
              input.click()
              if(input.checked!==checked) throw Error('Input did not toggle')
              const animations = row.getAnimations({subtree:true})
              for(const a of animations){ a.pause(); a.currentTime=0 }
              return {index,el,thumb,start,animations}
            })
          },checked)
          for(const time of [0,50,100,150,200]){
            const tag = [key,preference,checked,time].join('-')
            const rows = await page.evaluate(time=>window.tracks.map(({index,el,thumb,start,animations})=>{
              for(const a of animations) a.currentTime=time
              const style = getComputedStyle(el)
              return {index,x:thumb.getBoundingClientRect().x-start,background:style.backgroundColor,
                border:style.borderColor,ink:style.color}
            }),time)
            for(const row of rows){
              const track = tracks.find(t=>t.preference===preference&&t.checked===checked&&t.index===row.index)
              const expected = track.frames.find(f=>f.time===time)
              for(const prop of ['x','background','border','ink']) assert.equal(row[prop],expected[prop],tag+' '+prop)
            }
            const hashes = await capture(page,store+'/'+tag+'.png',{frozen:true,store})
            frames[tag]={rows,hashes}
          }
          await page.evaluate(()=>{for(const t of window.tracks) for(const a of t.animations) a.finish()})
          await settle(page)
        }
        await page.close()
      }
    }
    assert.equal(Object.keys(frames).length,80)
    fs.writeFileSync(store+'/frames.json',JSON.stringify(frames))
    console.log(store)
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
