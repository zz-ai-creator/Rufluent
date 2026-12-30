const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {capture} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const code = require('esbuild').buildSync({entryPoints:['feedback_themes.jsx'],bundle:true,write:false}).outputFiles[0].text

async function run(){
  const root = fs.mkdtempSync('../../target/rust/feedback-themes-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key = theme+'-'+scale
      const page = await browser.newPage({viewport:{width:272,height:320},deviceScaleFactor:scale,
        colorScheme:theme,reducedMotion:'no-preference',offline:true})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Spinner')
      const states = []
      for(const name of ['custom','standard','restore','wave']){
        if(name==='standard' || name==='restore'){
          await page.mouse.click(136,32)
          await page.mouse.move(1,1)
        }
        const rows = await page.evaluate(async time=>{
          await document.fonts.ready
          const animations = document.getAnimations()
          for(const a of animations){a.pause();a.currentTime=time}
          await Promise.all(animations.map(a=>a.ready))
          const parts = []
          function add(name,node){
            const {x,y,width,height}=node.getBoundingClientRect()
            const css=getComputedStyle(node)
            parts.push({name,box:[x,y,width,height],color:css.color,background:css.backgroundColor,
              value:node.getAttribute('aria-valuenow')})
          }
          add('button',document.querySelector('button'))
          for(const el of document.querySelectorAll('.fui-ProgressBar')){
            const label=el.getAttribute('aria-label')
            add(label,el)
            add(label+'.bar',el.querySelector('.fui-ProgressBar__bar'))
          }
          document.querySelectorAll('.fui-SkeletonItem').forEach((el,i)=>add('placeholder'+i,el))
          for(const el of document.querySelectorAll('.fui-Spinner')){
            const label=document.getElementById(el.getAttribute('aria-labelledby'))
            add(label.textContent,el)
            add(label.textContent+'.label',label)
            add(label.textContent+'.ring',el.querySelector('.fui-Spinner__spinner'))
          }
          return parts
        },name==='wave'?1500:0)
        assert.equal(rows.length,19)
        const hashes=await capture(page,root+'/'+key+'-'+name+'.png',{frozen:true})
        states.push({name,rows,hashes})
      }
      assert.deepEqual(states[0].hashes,states[2].hashes)
      assert.notEqual(states[0].hashes[0],states[1].hashes[0])
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states},null,2))
      await page.close()
    }
  } finally { await browser.close() }
}
run().catch(e=>{console.error(e);process.exitCode=1})
