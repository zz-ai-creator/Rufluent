const assert=require('node:assert/strict')
const fs=require('node:fs')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const appearances=process.argv.includes('--appearances')
assert.equal(process.argv.length,appearances?3:2)
const code=require('esbuild').buildSync({entryPoints:['table_selection.jsx'],bundle:true,write:false}).outputFiles[0].text
const actions=[null,'Tab','Space','Tab','Space','Tab','Space','Shift+Tab',
  [140,116],{click:[38,116]},{click:[38,33]},{click:[18,72]},
  {click:[38,242]},{click:[38,206]},[632,466],332,640]
async function run(){
  const out=fs.mkdtempSync('../../target/rust/'+(appearances?'table-appearance-web-':'table-selection-web-'))
  console.log(out)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[],errors=[]
      const page=await browser.newPage({viewport:{width:640,height:480},deviceScaleFactor:scale,reducedMotion:'reduce'})
      page.on('pageerror',e=>errors.push(e.message))
      await page.setContent('<!doctype html><style>body{margin:0}.files{display:flex;flex-direction:column;gap:16px;padding:16px;height:480px;box-sizing:border-box}</style><div id="app"></div>')
      await page.evaluate(([d,a])=>{window.dark=d;window.appearances=a},[theme==='dark',appearances])
      await page.addScriptTag({content:code})
      await page.waitForSelector('tbody td')
      const cdp=await page.context().newCDPSession(page)
      for(const action of actions){
        if(Array.isArray(action))await page.mouse.move(...action)
        else if(typeof action==='string')await page.keyboard.press(action)
        else if(action?.click)await page.mouse.click(...action.click)
        else if(action)await page.setViewportSize({width:action,height:480})
        const shot=key+'-'+states.length+'.png'
        const frames=await capture(page,out+'/'+shot,{store:out+'/frames'})
        const snapshot=await page.evaluate(()=>{
          const boxes=[...document.querySelectorAll('table,thead,tbody,tr,th,td,input,.fui-Checkbox,.fui-Radio')].map(n=>{
            const {x,y,width,height}=n.getBoundingClientRect()
            const style=getComputedStyle(n)
            return {tag:n.localName,x,y,width,height,label:n.getAttribute('aria-label'),text:n.textContent,
              opacity:style.opacity,background:style.backgroundColor,checked:n.checked,mixed:n.indeterminate}
          })
          return {boxes,focus:document.activeElement.getAttribute('aria-label'),log:document.querySelector('#history').textContent}
        })
        const {nodes}=await cdp.send('Accessibility.getFullAXTree')
        const ax=nodes.filter(n=>!n.ignored&&['table','rowgroup','row','columnheader','cell','checkbox','radio'].includes(n.role.value))
          .map(n=>({role:n.role.value,name:n.name?.value,checked:n.properties?.find(p=>p.name==='checked')?.value.value}))
        assert.equal(ax.filter(n=>n.role==='checkbox').length,3)
        assert.equal(ax.filter(n=>n.role==='radio').length,2)
        assert.equal(snapshot.boxes.filter(n=>n.tag==='td'&&n.width===44).length,6)
        states.push({action,shot,frames,...snapshot,ax})
      }
      assert.equal(states.at(-1).log,'History ADNNADAI.')
      assert.deepEqual(errors,[])
      fs.writeFileSync(out+'/'+key+'.json',JSON.stringify({version,chrome:browser.version(),states},null,2))
      console.log(key,states.at(-1).log)
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
