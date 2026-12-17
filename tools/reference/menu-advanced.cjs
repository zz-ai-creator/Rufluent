const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['menu-advanced.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const root='../../.local/m10/menu-advanced'
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const cases={}
  try{
    for(const mode of ['local','controlled','locked','nested'])for(const scheme of ['light','dark'])for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:400,height:360},deviceScaleFactor:scale})
      const key=[mode,scheme,scale].join('-')
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(data=>{window.mode=data.mode;window.scheme=data.scheme},{mode,scheme})
      await page.addScriptTag({content:code})
      await page.waitForSelector('button,[role=menu]')
      const steps=cases[key]=[]
      const keys=mode==='nested'?['Tab','Enter','ArrowDown','ArrowRight','ArrowUp','ArrowLeft','ArrowRight','Enter']:['Tab','Space','ArrowDown','Space']
      for(const action of ['rest',...keys]){
        if(action!=='rest')await page.keyboard.press(action)
        await page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done()))))
        await settle(page)
        const state=await page.evaluate(()=>({
          events:window.log,focus:document.activeElement===document.body?null:document.activeElement.innerText,
          rows:[...document.querySelectorAll('button,[role^=menuitem],.fui-MenuItem__icon,.fui-MenuItem__submenuIndicator')].map(el=>{
            const {x,y,width,height}=el.getBoundingClientRect()
            return {label:el.innerText||el.classList[0],x,y,width,height,role:el.getAttribute('role')||el.tagName,
              checked:el.getAttribute('aria-checked'),expanded:el.getAttribute('aria-expanded')}
          })}))
        if(action==='ArrowRight'||action==='Space')state.frames=await capture(page,root+'/'+key+'-'+steps.length+'.png')
        steps.push({action,...state})
      }
      console.log(key,steps.map(s=>s.focus).join('/'),JSON.stringify(steps.at(-1).events))
      await page.close()
    }
    fs.writeFileSync('../../catalog/menu-advanced-react.json',JSON.stringify({version,browser:browser.version(),cases},null,2)+'\n')
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
