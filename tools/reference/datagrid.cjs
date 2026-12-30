const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['datagrid.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const intrinsic=process.argv[2]==='--intrinsic'
  const narrow=process.argv[2]==='--narrow'
  const density=['--small','--extra-small'].includes(process.argv[2]) ? process.argv[2].slice(2) : undefined
  const selection=['--multiselect','--single','--controlled'].includes(process.argv[2])?process.argv[2].slice(2):undefined
  assert.equal(process.argv.length,intrinsic||narrow||density||selection?3:2)
  const root=fs.mkdtempSync(selection?'../../target/rust/datagrid-'+selection+'-web-':density?'../../target/rust/datagrid-'+density+'-web-':narrow?'../../target/rust/datagrid-narrow-web-':intrinsic?'../../target/rust/datagrid-intrinsic-web-':'../../target/rust/datagrid-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[]
      const page=await browser.newPage({locale:"en-US",viewport:{width:640,height:420},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark=>window.dark=dark,theme==="dark")
      await page.evaluate(settings=>Object.assign(window,settings),{intrinsic,narrow,density,selection})
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-DataGrid')
      const cdp=await page.context().newCDPSession(page)
      const actions=selection?["start","Tab","Tab","Space","ArrowRight","ArrowDown","Space","ArrowDown","Space","Enter","ArrowLeft","Space","Tab","Shift+Tab",[42,123],"down","up",[340,172],"down","up",[42,84],"down","up",[42,84],"down","up",[630,390]]:["start","Tab","Tab","ArrowRight","ArrowDown","ArrowDown","ArrowRight","ArrowRight","Home","End","Control+Home","Control+End","ArrowUp","ArrowLeft","Enter","Space","Tab","Shift+Tab",[100,125],"down","up",[390,177],"down","up",[636,410],"ArrowUp","Shift+Tab"]
      if (density) {
        const small = density==='small'
        actions[18]=[100,small?118:112]
        actions[21]=[390,small?153:136]
      }
      for(const [i,action] of actions.entries()){
        if(Array.isArray(action))await page.mouse.move(...action)
        else if(action==='down')await page.mouse.down()
        else if(action==='up')await page.mouse.up()
        else if(i)await page.keyboard.press(action)
        await settle(page)
        const hashes=await capture(page,root+'/'+key+'-'+i+'.png',{store:root+'/frames',caret:'initial'})
        const dom=await page.evaluate(index=>{
          const boxes=[...document.querySelectorAll('[role=grid], [role=rowgroup], [role=row], [role=columnheader], [role=gridcell], [role=grid] input')].map(el=>{
            const {x,y,width,height}=el.getBoundingClientRect(),css=getComputedStyle(el)
            return {x,y,width,height,role:el.role||el.type,cls:el.classList[0]||el.type,text:el.textContent,tab:el.getAttribute('tabindex'),
              color:css.color,background:css.backgroundColor,padding:css.padding,border:css.borderBottom,
              flex:css.flex,display:css.display,font:css.font,outline:css.outline,focus:document.activeElement===el}
          })
          return {boxes,action:index,history:document.querySelector('#history')?.textContent,activeLabel:document.activeElement.getAttribute('aria-label')||undefined,focus:document.activeElement===document.body?null:document.activeElement.textContent}
        },action)
        const {nodes}=await cdp.send('Accessibility.getFullAXTree')
        const ax=nodes.filter(n=>!n.ignored&&['button','grid','rowgroup','row','columnheader','gridcell','checkbox','radio'].includes(n.role.value)).map(n=>({role:n.role.value,name:n.name?.value,value:n.value?.value,attrs:Object.fromEntries((n.properties||[]).map(p=>[p.name,p.value.value]))}))
        states.push({hashes,...dom,ax})
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states}))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
