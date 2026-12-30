const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['info.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/info-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[]
      const page=await browser.newPage({viewport:{width:480,height:400},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(flag=>window.dark=flag,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-InfoButton')
      const cdp=await page.context().newCDPSession(page)
      for(const action of ['start','Tab','Enter','Escape','Tab','Space','Tab','Enter','Tab','Shift+Tab','EndHover','down','up','outside','Code','Escape']){
        let point
        if(['EndHover','Code','outside'].includes(action)){
          const index={EndHover:3,Code:1,outside:4}[action]
          const b=await page.locator('button').nth(index).boundingBox()
          point=[b.x+b.width/2,b.y+b.height/2]
          if(action==='EndHover') await page.mouse.move(...point)
          else await page.mouse.click(...point)
        }else if(action==='down'||action==='up') await page.mouse[action]()
        else if(action!=='start') await page.keyboard.press(action)
        await settle(page)
        const hashes=await capture(page,root+'/'+key+'-'+states.length+'.png',{store:root+'/frames'})
        const sample=await page.evaluate(()=>{
          const boxes=[]
          for(const el of document.querySelectorAll('button,label,.fui-InfoLabel,svg,[role=note],[role=note]>div:first-child')){
            const {x,y,width,height}=el.getBoundingClientRect()
            if(!width||!height)continue
            const style=getComputedStyle(el)
            const css={}
            for(const prop of ['backgroundColor','color','padding','margin','gap','fontSize','lineHeight','display','borderRadius','borderWidth','transform','verticalAlign','outline','alignItems'])css[prop]=style[prop]
            boxes.push({tag:el.localName,kind:el.parentElement.matches('[role=note]')?'arrow':el.getAttribute('class')?.split(' ')[0],text:el.textContent,x,y,width,height,css})
          }
          return {boxes,history:[...window.changes],focus:document.activeElement.localName,
            note:document.querySelector('[role=note]')?.textContent??null}
        })
        const {nodes}=await cdp.send('Accessibility.getFullAXTree')
        const ax=nodes.filter(n=>!n.ignored&&['button','note'].includes(n.role.value)).map(n=>({
          role:n.role.value,name:n.name.value,...Object.fromEntries(n.properties.map(p=>[p.name,p.value.value]))
        }))
        assert.equal(ax.filter(n=>n.role==='button').length,5)
        assert.equal(ax.filter(n=>n.focused).length,Number(sample.focus!=='body'))
        assert.equal(ax.filter(n=>n.role==='note').length,Number(!!sample.note))
        assert.equal(ax.filter(n=>n.expanded).length,Number(!!sample.note))
        states.push({action,point,hashes,ax,...sample})
      }
      assert.deepEqual(states.at(-1).history,['A+','A-','C+','N+','T+','C+','C-'])
      assert.deepEqual(states[0].ax.map(n=>n.name),['About','Code information','Name information','Team information','Continue'])
      assert.equal(states.filter(s=>s.note).length,5)
      for(const state of states)assert.equal(state.boxes.filter(b=>b.kind==='arrow').length,Number(!!state.note))
      console.log(key,states.at(-1).history)
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,states}))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
