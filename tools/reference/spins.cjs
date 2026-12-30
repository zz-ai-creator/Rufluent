const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const inspectAX=process.argv.includes('--ax')
const status=process.argv.includes('--status')
assert(process.argv.slice(2).every(arg=>['--status','--ax'].includes(arg)))
const code=require('esbuild').buildSync({entryPoints:['spins.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync(inspectAX?'../../target/rust/spins-ax-':'../../target/rust/spins-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale
      const page=await browser.newPage({offline:true,viewport:{width:272,height:512},deviceScaleFactor:scale})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(d=>window.dark=d,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('input')
      const cdp=await page.context().newCDPSession(page)
      if(inspectAX) await cdp.send('Accessibility.enable')
      const states={}
      async function record(name){
        const history=status ? await page.evaluate(()=>{
          const root=document.querySelector('.fui-FluentProvider')
          let group=root.querySelector('#spin-history')
          if(!group){
            group=document.createElement('div')
            group.id='spin-history'
            group.style.cssText='display:flex;flex-direction:column'
            group.append(document.createElement('span'),document.createElement('span'))
            root.appendChild(group)
          }
          return ['Rejected','Limit'].map((label,i)=>{
            const field=group.children[i]
            const values=window.requests.filter(([name])=>name===label).map(r=>r[2]+',').join('')
            field.textContent=(i?'Limit ':'Trace ')+values+'|end'
            const {x,y,width,height}=field.getBoundingClientRect()
            return {text:field.textContent,x,y,width,height}
          })
        }) : undefined
        const frames=inspectAX?undefined:await capture(page,root+'/'+key+'-'+name+'.png',{store:root+'/frames'})
        const rows=await page.locator('input').evaluateAll(nodes=>nodes.map(el=>{
          function box(node){
            const {x,y,width,height}=node.getBoundingClientRect()
            return {x,y,width,height}
          }
          const root=el.parentElement
          const num=k=>el.hasAttribute(k)?Number(el.getAttribute(k)):null
          return {label:el.getAttribute('aria-label'),value:el.value,focused:el===document.activeElement,
            disabled:el.disabled,readOnly:el.readOnly,role:el.getAttribute('role'),
            valueMin:num('aria-valuemin'),valueMax:num('aria-valuemax'),valueNow:num('aria-valuenow'),
            root:box(root),input:box(el),
            buttons:Array.from(root.querySelectorAll('button'),b=>({label:b.getAttribute('aria-label'),
              disabled:b.disabled,tabIndex:b.tabIndex,...box(b)}))}
        }))
        assert.equal(rows.length,10)
        assert(rows.every(r=>r.role==='spinbutton'&&r.buttons.length===2&&r.buttons.every(b=>b.tabIndex===-1)))
        const ax=!inspectAX?undefined:(await cdp.send('Accessibility.getFullAXTree')).nodes
          .filter(n=>n.role?.value==='spinbutton')
          .map(n=>({name:n.name.value,value:n.value?.value,text:n.properties.find(p=>p.name==='valuetext')?.value.value}))
        if(inspectAX) assert.equal(ax.length,rows.length)
        states[name]={frames,rows,ax,history,requests:await page.evaluate(()=>window.requests)}
      }
      await record('rest')
      for(const [keyName,name] of [['Tab','focus'],['ArrowUp','step'],['PageDown','page'],
          ['Home','min'],['End','max'],['ArrowUp','clamp'],['Tab','readonly'],['ArrowDown','unchanged']]){
        await page.keyboard.press(keyName)
        await record(name)
      }
      assert.deepEqual(Object.values(states).map(s=>s.rows[0].value),['2','2','2.25','0.25','0','5','5','5','5'])
      assert(states.unchanged.rows[2].focused)
      await page.locator('input').first().focus()
      await page.keyboard.press('Control+a')
      await page.keyboard.type('1.75')
      await page.keyboard.press('Enter')
      await record('commit')
      await page.keyboard.press('Control+a')
      await page.keyboard.type('9')
      await page.keyboard.press('Escape')
      await record('cancel')
      await page.locator('input').last().focus()
      await page.keyboard.press('ArrowUp')
      await record('reject')
      await page.keyboard.press('ArrowUp')
      await record('retry')
      assert.equal(states.cancel.rows[0].value,'1.75')
      assert.equal(states.retry.rows[9].value,'3')
      const pointer=[]
      for(const index of [0,1]){
        const button=states.rest.rows[0].buttons[index]
        await page.mouse.move(button.x+button.width/2,button.y+button.height/2)
        for(const action of ['down','up']){
          await page.mouse[action]()
          pointer.push(await page.locator('input').first().evaluate(e=>[e.value,window.requests.length]))
        }
      }
      assert.deepEqual(pointer,[['2',8],['2',8],['1.75',9],['1.75',9]])
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states,pointer},null,2))
      await page.close()
      console.log(key)
    }
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
