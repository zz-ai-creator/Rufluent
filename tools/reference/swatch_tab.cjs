// Run from tools/reference, optionally passing an output parent inside target/rust.
const fs = require('node:fs')
const path = require('node:path')
const assert = require('node:assert/strict')
const fromReference = require('node:module').createRequire(path.resolve('package.json'))
const version = fromReference('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const base = path.resolve('../../target/rust')
const parent = path.resolve(process.argv[2] || base)
assert(parent === base || parent.startsWith(base + path.sep))
const root = fs.mkdtempSync(path.join(parent, 'swatch-tab-web-'))
console.log(root)
const temp = path.join(root,'temp')
fs.mkdirSync(temp)
process.env.TEMP = process.env.TMP = process.env.TMPDIR = temp
const {chromium} = fromReference('playwright-core')
const {capture, settle} = fromReference('./stable.cjs')
const code = fromReference('esbuild').buildSync({
  entryPoints:[path.join(__dirname,'swatch_tab.jsx')],nodePaths:[path.resolve('node_modules')],bundle:true,write:false
}).outputFiles[0].text
const actions = ["start","Tab","Tab","ArrowRight","ArrowDown","ArrowLeft","ArrowUp","End","Home","Space","Tab","Tab","Enter","Tab","Shift+Tab","Shift+Tab","Shift+Tab","Shift+Tab",[70,86],"down","up",[102,86],"down","up",[134,86],"down","up",[450,400],"Tab","Tab","Enter","Shift+Tab","Shift+Tab","ArrowLeft","Space","Tab","Tab","Space","Shift+Tab","Shift+Tab","Shift+Tab","ArrowDown","Shift+Tab","Shift+Tab"]

async function run() {
  const browser = await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking']})
  try {
    for(const theme of ['light','dark']) for(const scale of [1,2]) {
      const key=theme+'-'+scale, states=[], blocked=[]
      const page=await browser.newPage({locale:'en-US',viewport:{width:480,height:520},
        deviceScaleFactor:scale,reducedMotion:'reduce',offline:true,serviceWorkers:'block'})
      await page.route('**/*',route=>{blocked.push(route.request().url());return route.abort()})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-SwatchPicker')
      const cdp=await page.context().newCDPSession(page)
      for(const [i,action] of actions.entries()) {
        if(Array.isArray(action)) await page.mouse.move(...action)
        else if(action==='down') await page.mouse.down()
        else if(action==='up') await page.mouse.up()
        else if(i) await page.keyboard.press(action)
        await settle(page)
        const hashes=await capture(page,root+'/'+key+'-'+i+'.png',{store:root+'/frames',caret:'initial'})
        const dom=await page.evaluate(()=>{
          const boxes=[...document.querySelectorAll('.fui-SwatchPicker,.fui-ColorSwatch')].map(el=>{
            const {x,y,width,height}=el.getBoundingClientRect()
            return {x,y,width,height,cls:el.classList[0],name:el.getAttribute('aria-label'),
              tabIndex:el.tabIndex,checked:el.getAttribute('aria-checked'),disabled:el.matches(':disabled')}
          })
          const active=document.activeElement
          return {boxes,focus:active===document.body?null:active.getAttribute('aria-label')||active.textContent,
            history:document.querySelector('#log').textContent,keys:document.querySelector('#keys').textContent,
            mode:document.querySelector('#mode').textContent}
        })
        const {nodes}=await cdp.send('Accessibility.getFullAXTree')
        const ax=nodes.filter(n=>!n.ignored&&['radiogroup','radio','button'].includes(n.role.value))
          .map(n=>({role:n.role.value,name:n.name?.value,attrs:Object.fromEntries((n.properties||[]).map(p=>[p.name,p.value.value]))}))
        states.push({action,hashes,...dom,ax})
      }
      fs.writeFileSync(path.join(root,key+'.json'),JSON.stringify({version,browser:browser.version(),
        scenario:'swatch-tab',theme,scale,blocked,states},null,2)+'\n')
      await page.close()
      assert.deepEqual(blocked,[])
      console.log(key,states.length,states.at(-1).history,states.at(-1).keys)
      if(key==='light-1') console.log(states.map(s=>s.focus).join(' > '))
    }
  } finally {await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
