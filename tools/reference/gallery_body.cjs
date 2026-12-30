// Run in tools/reference. Two panel tails share one capture per theme and scale.
const fs=require('node:fs')
const path=require('node:path')
const req=require('node:module').createRequire(path.resolve('package.json'))
const {chromium}=req('playwright-core')
const {settle,capture}=req('./stable.cjs')
const assert=require('node:assert/strict')
const version=req('@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const source=fs.readFileSync('../../apps/gallery/src/App.rv','utf8')
const css=['page','reviewSchedule','noteActions','rail, .panel, .card'].map(n=>{
  const rule=source.match(new RegExp('\\.'+n.replaceAll('.','\\.')+'\\s*\\{[^}]*\\}'))
  assert(rule,n)
  return rule[0]
}).join('\n')
const code=req('esbuild').buildSync({
 stdin:{contents:fs.readFileSync(path.join(__dirname,'gallery_body.jsx'),'utf8'),loader:'jsx',resolveDir:process.cwd()},
 bundle:true,write:false
}).outputFiles[0].text
;(async()=>{
 const root=fs.mkdtempSync('../../target/rust/gallery-body-web-')
 console.log(path.resolve(root))
 const browser=await chromium.launch({channel:'chrome',headless:true,args:['--disable-partial-raster','--num-raster-threads=1']})
 try{
  for(const theme of ['light','dark'])for(const scale of [1,2]){
   const key=theme+'-'+scale
   const page=await browser.newPage({offline:true,viewport:{width:1192,height:180},deviceScaleFactor:scale,colorScheme:theme,reducedMotion:'reduce'})
   const errors=[]
   page.on('pageerror',e=>errors.push(String(e)))
   await page.setContent('<!doctype html><style>html,body,main{height:100%;margin:0}'+css+'</style><main></main>')
   await page.evaluate(t=>window.dark=t==='dark',theme)
   await page.addScriptTag({content:code})
   await page.waitForSelector('.noteActions')
   await settle(page)
   const states=await page.evaluate(()=>[...document.querySelectorAll('.panel')].map(panel=>{
    function measure(el){
     const {x,y,width,height}=el.getBoundingClientRect()
     return {x,y,width,height,text:el.textContent}
    }
    return {panel:measure(panel),provider:measure(panel.firstElementChild),more:measure(panel.querySelector('.reviewSchedule button')),
     body:measure(panel.querySelector('.reviewSchedule').lastElementChild),
     buttons:[...panel.querySelectorAll('.noteActions button')].map(measure)}
   }))
   assert.deepEqual(states.map(v=>v.body.text),['','More actions: Print, Export'])
   assert.deepEqual(states.map(v=>v.body.height),[0,20])
   const frames=await capture(page,path.join(root,key+'.png'),{store:path.join(root,'frames')})
   assert.deepEqual(errors,[])
   fs.writeFileSync(path.join(root,key+'.json'),JSON.stringify({version,browser:browser.version(),theme,scale,states,frames,css},null,2))
   await page.close()
  }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})