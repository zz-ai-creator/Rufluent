const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['switches.jsx'],bundle:true,write:false}).outputFiles[0].text

const fluent=process.argv.includes('--fluent')

// Preserve React requests and the document's post-restoration DOM changes separately.
function recordDom(){
  window.nativeEvents=[]
  for(const type of ['focusin','focusout','pointerdown','pointerup','mousedown','mouseup','input','change','click','keydown','keyup']){
    document.addEventListener(type,e=>{
      const n=e.target.closest('button,input,label')||e.target
      window.nativeEvents.push({type,key:e.key,trusted:e.isTrusted,defaultPrevented:e.defaultPrevented,
        focused:document.activeElement.id||document.activeElement.tagName,tag:n.tagName,
        name:n.labels?.[0]?.textContent||n.getAttribute('aria-label')||n.textContent,checked:n.checked})
    })
  }
}

function readExtras(){
  function describe(el){
    const {x,y,width,height}=el.getBoundingClientRect()
    const {fontFamily,fontWeight,fontSize,lineHeight,backgroundColor,color,borderTopColor,borderTopWidth,
      borderRadius,padding}=getComputedStyle(el)
    return {text:el.textContent,focus:el===document.activeElement,box:{x,y,width,height},
      style:{fontFamily,fontWeight,fontSize,lineHeight,backgroundColor,color,borderTopColor,borderTopWidth,borderRadius,padding}}
  }
  return {reverse:describe(document.getElementById('reverse')),status:describe(document.getElementById('status')),
    dom:window.nativeEvents}
}

function verifyFluent(states){
  assert.equal(Object.keys(states).length,15)
  for(const [name,state] of Object.entries(states)){
    const focused={focus:'Sync',before:'Before',locked:'Locked',reject:'Rejected'}[name]
    assert.deepEqual(state.rows.filter(r=>r.focused).map(r=>r.label),focused?[focused]:[],name)
    const log=name==='reject'?'+T+T+':name==='before'||name==='locked'?'+':''
    assert.equal(state.status.text,'Events '+log+'|end',name)
    assert.equal(state.reverse.text,'Reverse')
    assert(state.reverse.focus===!!state.curves&&!state.status.focus)
    if(state.curves){
      assert.equal(state.curves.length,14)
      assert.equal(state.rows[0].checked,name.startsWith('on'))
      assert.equal(state.rows[1].checked,name.startsWith('off'))
    }
  }
  const {rows,dom}=states.reject
  assert(!rows[8].checked)
  assert.deepEqual(dom.filter(e=>e.type==='click'&&e.tag==='BUTTON').map(e=>e.name),['Reverse','Reverse'])
  assert.deepEqual(dom.filter(e=>e.type==='change').map(e=>[e.name,e.checked]),
    [['Before',true],['Rejected',false],['Rejected',false]])
}

async function run(){
  const root=fs.mkdtempSync(fluent?'../../target/rust/switches-fluent-web-':'../../target/rust/switches-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]) for(const motion of ['no-preference','reduce']){
      const key=theme+'-'+scale+'-'+motion
      const page=await browser.newPage({viewport:{width:320,height:560},deviceScaleFactor:scale,reducedMotion:motion,
        ...(fluent?{offline:true,colorScheme:theme}:{})})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(({dark,fluent})=>{window.dark=dark;window.fluent=fluent},{dark:theme==='dark',fluent})
      if(fluent)await page.evaluate(recordDom)
      await page.addScriptTag({content:code})
      if(fluent)assert.equal(await page.getByRole('button',{name:'Reverse',exact:true}).count(),1)
      const states={}
      async function record(name,frozen=false){
        const frames=await capture(page,root+'/'+key+'-'+name+'.png',{frozen,store:root+'/frames'})
        const rows=await page.locator('input').evaluateAll(inputs=>inputs.map(input=>{
          const box=el=>{
            const {x,y,width,height}=el.getBoundingClientRect()
            return {x,y,width,height}
          }
          const label=input.labels[0],root=input.parentElement,track=root.querySelector('.fui-Switch__indicator')
          const style=getComputedStyle(track)
          return {label:label.firstChild.textContent,caption:box(label),root:box(root),input:box(input),
            track:box(track),thumb:box(track.firstElementChild),fill:style.backgroundColor,
            color:style.color,border:style.borderTopColor,disabled:input.disabled,
            ariaDisabled:input.getAttribute('aria-disabled'),checked:input.checked,
            required:input.required,focused:document.activeElement===input}
        }))
        assert.equal(rows.length,9)
        states[name]={frames,rows,events:await page.evaluate(()=>window.events)}
        if(fluent)Object.assign(states[name],await page.evaluate(readExtras))
      }
      await record('rest')
      for(const enabled of [true,false]){
        if(fluent){
          // Pause in this click task, before even a reduced-motion transition ends.
          await page.evaluate(()=>window.addEventListener('click',event=>{
            if(!event.isTrusted||!event.target.closest('#reverse'))throw Error('Unexpected Reverse activation')
            window.animations=document.getAnimations().filter(a=>!a.effect.target.closest('#reverse'))
            for(const a of window.animations){a.pause();a.currentTime=0}
          },{once:true}))
          const box=states.rest.reverse.box
          await page.mouse.click(box.x+box.width/2,box.y+box.height/2)
          await page.mouse.move(1,1)
        }
        const curves=await page.evaluate(enabled=>{
          if(window.fluent){
            for(const a of document.getAnimations())if(a.effect.target.closest('#reverse'))a.finish()
          }else{
            window.renderSwitches(enabled)
            window.animations=document.getAnimations()
          }
          return window.animations.map(a=>{
            a.pause()
            a.currentTime=0
            return {property:a.transitionProperty,duration:a.effect.getTiming().duration}
          })
        },enabled)
        assert.equal(curves.filter(a=>a.property==='transform').length,2)
        assert(curves.every(a=>Math.abs(a.duration-(motion==='reduce'?0.01:200))<0.00001))
        for(const time of [0,50,100,150,200]){
          await page.evaluate(time=>{for(const a of window.animations)a.currentTime=time},time)
          const name=(enabled?'on':'off')+time
          await record(name,true)
          states[name].curves=curves
        }
        await page.evaluate(()=>{for(const a of window.animations)a.finish()})
      }
      if(fluent){
        await page.mouse.click(300,510)
        assert(await page.evaluate(()=>document.activeElement===document.body))
      }
      await page.keyboard.press('Tab')
      await record('focus')
      if(fluent){
        const {x,y,width,height}=states.focus.rows[2].caption
        await page.mouse.click(Math.round(x+width/2),Math.round(y+height/2))
      }else await page.locator('label').filter({hasText:'Before'}).click()
      await record('before')
      for(let i=0;i<3;i++)await page.keyboard.press('Tab')
      await page.keyboard.press('Space')
      await record('locked')
      assert(states.locked.rows[7].focused&&!states.locked.rows[7].checked)
      await page.keyboard.press('Tab')
      await page.keyboard.press('Space')
      await page.keyboard.press('Space')
      await record('reject')
      assert.deepEqual(states.reject.events,[['Before',true],['Rejected',true],['Rejected',true]])
      const result={version,browser:browser.version(),states}
      if(fluent)Object.assign(result,{fluent,theme,scale,motion})
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify(result,null,2))
      if(fluent)verifyFluent(states)
      await page.close()
      console.log(key)
    }
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
