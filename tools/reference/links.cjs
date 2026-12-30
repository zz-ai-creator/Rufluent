const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const status=process.argv[2]==='--status'
assert.equal(process.argv.length,status?3:2)
const code=require('esbuild').buildSync({entryPoints:['links.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/links-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale,steps=[]
      const page=await browser.newPage({offline:true,viewport:{width:240,height:400},deviceScaleFactor:scale})
      await page.route('**/*',route=>route.abort())
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(d=>window.dark=d,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Link')
      await settle(page)
      async function record(action,frame){
        const history=status?await page.evaluate(()=>{
          const root=document.querySelector('.fui-FluentProvider')
          let line=root.querySelector('#history')
          if(!line){
            line=document.createElement('span')
            line.id='history'
            root.appendChild(line)
          }
          line.textContent='Clicks '+window.activations.map(item=>item[0][0]).join('')+'|end'
          const {x,y,width,height}=line.getBoundingClientRect()
          return {text:line.textContent,x,y,width,height}
        }):undefined
        const frames=frame?await capture(page,root+'/'+key+'-'+frame+'.png',{store:root+'/frames'}):undefined
        const rows=await page.locator('.fui-Link').evaluateAll(nodes=>nodes.map(el=>{
          const {x,y,width,height}=el.getBoundingClientRect(),css=getComputedStyle(el)
          return {name:el.textContent,tag:el.tagName,role:el.getAttribute('role')||(el.tagName==='A'?'link':'button'),
            href:el.getAttribute('href'),disabled:el.getAttribute('aria-disabled')==='true',
            focused:document.activeElement===el,tabIndex:el.tabIndex,x,y,width,height,
            fontSize:css.fontSize,fontWeight:css.fontWeight,lineHeight:css.lineHeight,color:css.color,
            decoration:[css.textDecorationLine,css.textDecorationStyle,css.textDecorationColor] }
        }))
        assert.equal(rows.length,10)
        steps.push({action,frame,frames,history,rows,log:await page.evaluate(()=>window.activations)})
      }
      const press=async(key,frame)=>{await page.keyboard.press(key);await record({key},frame)}
      await record(null,'rest')
      await press('Tab','keyboard')
      await press('Space')
      assert.equal(steps.at(-1).log.length,0)
      await press('Enter')
      await press('Tab','action')
      await press('Space')
      await press('Enter')
      for(const name of ['More','Terms','Details','Read only','Unavailable','Finish']){
        await press('Tab',name==='Read only'?'disabled-focus':undefined)
        assert.equal(steps.at(-1).rows.find(r=>r.focused)?.name,name)
        if(name==='Read only'||name==='Unavailable'){
          await press('Space')
          await press('Enter')
          assert.equal(steps.at(-1).log.length,3)
        }
      }
      for(const name of ['Guide','Terms','Locked','Read only','Blocked','Unavailable']){
        const box=steps[0].rows.find(r=>r.name===name)
        const point=[Math.round(box.x+box.width/2),Math.round(box.y+box.height/2)]
        const suffix=name==='Guide'?'brand':name==='Terms'?'subtle':undefined
        await page.mouse.move(...point)
        await record({pointerMove:point},suffix&&suffix+'-hover')
        await page.mouse.down()
        await record({pointerDown:point},suffix&&suffix+'-pressed')
        await page.mouse.up()
        await record({pointerUp:point})
      }
      assert.deepEqual(steps.at(-1).log.map(r=>r[0]),['Guide','Expand','Expand','Guide','Terms'])
      assert.equal(page.url(),'about:blank')
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),steps},null,2))
      await page.close()
      console.log(key,steps.length)
    }
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
