const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['tags.jsx'],bundle:true,write:false}).outputFiles[0].text
const compact=process.argv.includes('--compact')
const controlled=process.argv.includes('--controlled')
assert(!(controlled&&compact))
const keys=controlled?['start','Tab','ArrowLeft','Enter','ArrowRight','Space','Tab','Space','Enter','ArrowDown','Enter','Shift+Tab','Tab']:compact?['start']:['start','Tab','ArrowRight','Backspace','Enter','Home','Delete','Tab','Space',
  'ArrowRight','Delete','Enter','ArrowRight','Backspace','Tab','ArrowRight','Tab','End',
  'Shift+Tab','hover','down','up']
async function run(){
  const root=fs.mkdtempSync('../../target/rust/tags-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale
      const page=await browser.newPage({viewport:compact?{width:240,height:120}:{width:480,height:320},deviceScaleFactor:scale})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(flags=>Object.assign(window,flags),{dark:theme==='dark',compact,controlled})
      await page.addScriptTag({content:code})
      await page.waitForSelector('[role=toolbar]')
      const states=[]
      const cdp=await page.context().newCDPSession(page)
      for(const action of keys){
        if(action==='hover') await page.getByRole('button',{name:'Alpha'}).hover()
        else if(action==='down'||action==='up') await page.mouse[action]()
        else if(action!=='start') await page.keyboard.press(action)
        const hashes=await capture(page,root+'/'+key+'-'+states.length+'.png',{store:root+'/frames'})
        const state=await page.evaluate(()=>({
          history:window.compact?'':document.getElementById('log').textContent,
          boxes:[...document.querySelectorAll(window.compact?'[role=toolbar],button,svg':'[role=toolbar],.fui-Tag,.fui-InteractionTag,button')].map(el=>{
            const {x,y,width,height}=el.getBoundingClientRect()
            const style=getComputedStyle(el)
            const children=Array.from(el.children,c=>{
              const s=getComputedStyle(c),b=c.getBoundingClientRect()
              return [c.className.baseVal??c.className.split(' ')[0],b.x-x,b.y-y,b.width,b.height,s.color,s.padding,s.fontSize,s.lineHeight,s.fontWeight]
            })
            return {children,kind:el.getAttribute('class').split(' ')[0],tag:el.localName,text:el.textContent,
              x,y,width,height,styles:Object.fromEntries(['padding','gap','color','backgroundColor','borderColor','borderRadius','boxShadow','gridTemplateColumns','borderWidth','outline','fontSize','lineHeight','fontWeight'].map(k=>[k,style[k]]))}
          })
        }))
        const {nodes}=await cdp.send('Accessibility.getFullAXTree')
        state.ax=nodes.filter(n=>!n.ignored&&['button','toolbar'].includes(n.role.value)).map(n=>({
          role:n.role.value,name:n.name.value,...Object.fromEntries(n.properties.map(p=>[p.name,p.value.value]))
        }))
        assert.equal(state.ax.filter(n=>n.role==='toolbar').length,compact||controlled?2:5)
        states.push({action,hashes,...state})
        if(states.length===1) fs.writeFileSync(root+'/'+key+'.html',await page.content())
      }
      console.log(key,states.map(s=>s.ax.find(n=>n.focused)?.name||'-').join('/'),states.at(-1).history)
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,states}))
      await page.close()
    }
  } finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
