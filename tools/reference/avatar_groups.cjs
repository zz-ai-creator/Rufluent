const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['avatar_groups.jsx'],bundle:true,write:false}).outputFiles[0].text
const restore=process.argv[3]==='--restore-frame'
const restoreAt=restore && process.argv.length===5?Number(process.argv[4]):null
if(restore){
  assert.equal(process.argv[2],'--local-dir')
  assert(process.argv.length===4 || (Number.isInteger(restoreAt) && restoreAt>=0 && restoreAt<6))
}
const sampleFrame=restore?require('./restore_frame.cjs'):capture
const fullRaster=process.argv.includes('--full-raster-probe')
if(fullRaster)assert.deepEqual(process.argv.slice(2),['--local-dir','--full-raster-probe'])
async function run(){
  const root=fs.mkdtempSync(restore?'../../target/rust/avatar-restore-':fullRaster?'../../target/rust/avatar-full-raster-probe-':'../../target/rust/avatar-groups-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true,...(fullRaster?{args:['--disable-partial-raster']}:{})})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[]
      const page=await browser.newPage({viewport:{width:360,height:520},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(flags=>Object.assign(window,flags),{dark:theme==='dark',direction:process.argv.includes('--direction'),localDir:process.argv.includes('--local-dir')})
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-AvatarGroup')
      const cdp=await page.context().newCDPSession(page)
      for(const action of ['start','Tab','Enter','Tab','Shift+Tab','Space']){
        if(action!=='start')await page.keyboard.press(action)
        await settle(page)
        const hashes=await sampleFrame(page,root+'/'+key+'-'+states.length+'.png',{store:root+'/frames'})
        const groups=await page.evaluate(()=>{
          function box(el){
            const {x,y,width,height}=el.getBoundingClientRect()
            const css=getComputedStyle(el)
            return {x,y,width,height,margin:css.margin,outline:css.outline,border:css.border,padding:css.padding,
              radius:css.borderRadius,shadow:css.boxShadow,display:css.display,gap:css.gap}
          }
          return [...document.querySelectorAll('.fui-AvatarGroup')].map(g=>({
            name:g.getAttribute('aria-label'),box:box(g),items:[...g.children].map(item=>{
              const avatar=item.querySelector('[role=img]')
              return {box:box(item),avatar:box(avatar),name:avatar.getAttribute('aria-label'),initials:avatar.textContent}
            })
          }))
        })
        const {nodes}=await cdp.send('Accessibility.getFullAXTree')
        const ax=nodes.filter(n=>!n.ignored&&['button','image','group'].includes(n.role.value)).map(n=>({
          role:n.role.value,name:n.name.value,focused:n.properties.some(p=>p.name==='focused'&&p.value.value)
        }))
        assert.equal(groups.length,7)
        assert.deepEqual(ax.filter(n=>n.role==='group').map(n=>n.name),groups.map(g=>g.name))
        assert.deepEqual(ax.filter(n=>n.role==='image').map(n=>n.name),groups.flatMap(g=>g.items.map(i=>i.name)))
        assert(groups.every(g=>g.items.length===3&&g.box.y+g.box.height<=520))
        states.push({action,hashes,groups,ax})
      }
      assert.deepEqual(states.map(s=>s.ax.find(n=>n.focused)?.name),[undefined,'Resize','Resize','Done','Resize','Resize'])
      assert.deepEqual(states[1].groups,states[5].groups)
      const restored=await page.evaluate(async urls=>{
        const rgba=await Promise.all(urls.map(async url=>{
          const image=new Image()
          image.src=url
          await image.decode()
          const canvas=document.createElement('canvas')
          canvas.width=image.width
          canvas.height=image.height
          const ctx=canvas.getContext('2d')
          ctx.drawImage(image,0,0)
          return ctx.getImageData(0,0,canvas.width,canvas.height).data
        }))
        return rgba[0].length===rgba[1].length&&rgba[0].every((v,i)=>v===rgba[1][i])
      },[1,5].map(i=>'data:image/png;base64,'+fs.readFileSync(root+'/'+key+'-'+i+'.png').toString('base64')))
      if(restore && !restored){
        console.error(key,'diagnostic changed pixels after returning to the initial size')
        process.exitCode=1
      }else assert(restored)
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,...(restore?{probe:'restore-frame',restoreAt,restored,browser:browser.version()}:fullRaster?{probe:'disable-partial-raster',browser:browser.version()}:{}),direction:process.argv.includes('--direction'),localDir:process.argv.includes('--local-dir'),states}))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
