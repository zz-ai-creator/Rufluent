// Run from tools/reference. The optional output parent must be inside target/rust.
const fs=require('node:fs')
const path=require('node:path')
const assert=require('node:assert/strict')
const fromReference=require('node:module').createRequire(path.resolve('package.json'))
const {chromium}=fromReference('playwright-core')
const {capture,settle}=fromReference('./stable.cjs')
const version=fromReference('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=fromReference('esbuild').buildSync({
  entryPoints:[path.join(__dirname,'nav-toggle.jsx')],nodePaths:[path.resolve('node_modules')],bundle:true,write:false
}).outputFiles[0].text

const mode='--split-toggle'
const actions=['start','Tab','Tab','Tab','Enter','Tab','Space','Enter','Tab','Tab','Space',
  'Tab','Tab','Enter','Tab','Tab','Space','Enter','Tab','Enter','Tab','Shift+Tab']
for(const pt of [[126,128],[246,128],[246,168],[246,208],[246,248],[140,288]]) actions.push(pt,'down','up')
actions.push([620,390])

async function run(){
  const base=path.resolve('../../target/rust')
  const parent=path.resolve(process.argv[2]||base)
  assert(parent===base||parent.startsWith(base+path.sep))
  const root=fs.mkdtempSync(path.join(parent,'nav-split-toggle-web-')).replaceAll('\\','/')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking']})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[],blocked=[]
      const page=await browser.newPage({locale:'en-US',viewport:{width:640,height:420},deviceScaleFactor:scale,
        reducedMotion:'reduce',offline:true,serviceWorkers:'block'})
      await page.route('**/*',route=>{blocked.push(route.request().url());return route.abort()})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark=>{
        window.dark=dark
        window.clickLog=[]
        for(const capture of [true,false]) document.addEventListener('click',ev=>{
          const button=ev.target.closest('button')
          if(button) window.clickLog.push({capture,name:button.getAttribute('aria-label')||button.textContent,
            pressed:button.getAttribute('aria-pressed'),cancelable:ev.cancelable,defaultPrevented:ev.defaultPrevented,
            detail:ev.detail,pointerType:ev.pointerType})
        }, capture)
      },theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Nav')
      const cdp=await page.context().newCDPSession(page)
      for(const [i,action] of actions.entries()){
        if(Array.isArray(action)) await page.mouse.move(...action)
        else if(action==='down') await page.mouse.down()
        else if(action==='up') await page.mouse.up()
        else if(i) await page.keyboard.press(action)
        await settle(page)
        const hashes=await capture(page,root+'/'+key+'-'+i+'.png',{store:root+'/frames',caret:'initial'})
        const dom=await page.evaluate(index=>{
          const boxes=[...document.querySelectorAll('nav,nav button')].map(el=>{
            const {x,y,width,height}=el.getBoundingClientRect(),css=getComputedStyle(el)
            const line=getComputedStyle(el,'::after')
            return {x,y,width,height,tag:el.localName,cls:el.classList[0],text:el.getAttribute('aria-label')||el.textContent,
              pressed:el.getAttribute('aria-pressed'),expanded:el.getAttribute('aria-expanded'),path:el.querySelector('svg path')?.getAttribute('d'),
              current:el.getAttribute('aria-current'),href:el.getAttribute('href'),disabled:el.matches(':disabled'),
              ariaDisabled:el.getAttribute('aria-disabled'),tab:el.tabIndex,focus:document.activeElement===el,
              color:css.color,opacity:css.opacity,pointerEvents:css.pointerEvents,background:css.backgroundColor,padding:css.padding,margin:css.margin,
              border:css.border,borderRight:css.borderRight,font:css.font,outline:css.outline,shadow:css.boxShadow,
              after:[line.content,line.width,line.height,line.left,line.top,line.backgroundColor,line.borderRadius]}
          })
          return {parts:[],boxes,action:index,history:document.querySelector('#history').textContent,
            activeLabel:document.activeElement.getAttribute('aria-label')||undefined,focus:document.activeElement===document.body?null:document.activeElement.textContent,
            clicks:window.clickLog.splice(0)}
        },action)
        const {nodes}=await cdp.send('Accessibility.getFullAXTree')
        const ax=nodes.filter(n=>!n.ignored&&['button','link','navigation','heading','separator'].includes(n.role.value))
          .map(n=>({role:n.role.value,name:n.name?.value,value:n.value?.value,attrs:Object.fromEntries((n.properties||[]).map(p=>[p.name,p.value.value]))}))
        states.push({hashes,...dom,ax})
        if(!i) console.log(key,dom.boxes.map(b=>[b.text,b.x,b.y,b.width,b.height,b.pressed]))
        if(dom.clicks.length) console.log(key,i,dom.history,dom.clicks.at(-1).name,dom.clicks.at(-1).defaultPrevented)
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,mode,browser:browser.version(),states,blocked}))
      assert.deepEqual(blocked,[])
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
