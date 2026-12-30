const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['nav-providers.jsx'],bundle:true,write:false}).outputFiles[0].text

async function run(){
  const controls=process.argv[2]==='--controls'
  const pixels=process.argv[2]==='--pixels'||controls
  const edges=process.argv[2]==='--edges'||pixels
  assert.equal(process.argv.length,edges?3:2)
  const root=fs.mkdtempSync('../../target/rust/nav-overlap-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true,args:['--disable-partial-raster','--num-raster-threads=1','--run-all-compositor-stages-before-draw']})
  try{
    for(const scale of controls?[1,2]:pixels?[1,1.25,1.3,1.4,1.49,1.5,2]:edges?[1,1.25,1.5,1.75,2]:[1,1.5,2]){
      const page=await browser.newPage({offline:true,locale:'en-US',viewport:{width:580,height:controls?360:560},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.addScriptTag({content:code})
      await page.waitForSelector('button')
      const cdp=await page.context().newCDPSession(page)
      let layers=[]
      cdp.on('LayerTree.layerTreeDidChange',e=>{layers=e.layers||[]})
      await cdp.send('LayerTree.enable')
      if(controls){
        const states=[]
        const keys=['Tab','Enter','Tab','Tab','Tab','Tab','Tab','Tab']
        for(const [i,key] of keys.entries()){
          await page.keyboard.press(key)
          await settle(page)
          if(![0,1,7].includes(i))continue
          for(const [kind,css] of Object.entries({
            base:'/**/',flat:'button:focus{outline:none!important;box-shadow:none!important}button:focus::after{display:none!important}',
            status:'#links+span{visibility:hidden!important}',
            noMotion:'#links *,#links *::before,#links *::after{animation:none!important;transition:none!important;transform:none!important;rotate:none!important;will-change:auto!important}',
            isolated:'#links{isolation:isolate}',local:'#links{position:relative;z-index:0}',
            transparent:'button:focus{background:transparent!important}',
            zero:'button:focus{z-index:0!important}',auto:'button:focus{z-index:auto!important}',
            cancelRotate:'/**/',cancelOpacity:'/**/',cancel:'/**/'
          })){
            if(kind.startsWith('cancel'))await page.evaluate(mode=>{
              window.probeAnimations=document.querySelector('#links').getAnimations({subtree:true}).filter(a=>
                mode==='cancel'||a.effect.getKeyframes().some(k=>(mode==='cancelRotate'?'rotate':'opacity') in k))
              for(const a of window.probeAnimations)a.cancel()
            },kind)
            const st=await page.addStyleTag({content:css})
            await settle(page)
            const rects=await page.evaluate(()=>[...document.querySelectorAll('button,#links+span')].map(n=>{
              const r=n.getBoundingClientRect()
              return [n.textContent.trim(),r.x,r.y,r.width,r.height]
            }))
            await page.screenshot({path:root+'/'+scale+'-'+(i+1)+'-'+kind+'.png'})
            const visible=[]
            for(const l of layers.filter(l=>l.drawsContent&&l.transform)){
              const why=await cdp.send('LayerTree.compositingReasons',{layerId:l.layerId})
              visible.push([l.width,l.height,...l.transform.slice(12,14),why.compositingReasonIds])
            }
            states.push({frame:i+1,kind,rects,visible})
            await st.evaluate(n=>n.remove())
            if(kind.startsWith('cancel'))await page.evaluate(()=>{
              for(const a of window.probeAnimations){a.play();a.finish()}
            })
            await settle(page)
          }
        }
        fs.writeFileSync(root+'/'+scale+'.json',JSON.stringify({version,browser:browser.version(),scale,states},null,2))
        await page.close()
        continue
      }
      for(const key of ['Tab','Enter','Tab','Tab','Tab','Tab','Tab','Tab']){
        await page.keyboard.press(key)
        await settle(page)
      }
      const data=[]
      for(const width of pixels?[240]:edges?[160,200,240,280,320]:[160,240,320]){
        const sizes=await page.evaluate(()=>{
          const r=document.activeElement.getBoundingClientRect()
          const outline=parseFloat(getComputedStyle(document.activeElement).outlineWidth)
          return [r.width,r.height,outline]
        })
        const split=(10000*scale*scale+width*28+(sizes[0]+4)*(sizes[1]+4))/(width+2)-28-sizes[1]-4
        const gaps=Array.from({length:11},(_,i)=>Math.max(0,Math.floor(split)-5+i))
        for(const gap of edges?gaps:[0,10,20,30,40,50,60,70,80,90,100,130,160,200]){
          const dims=await page.evaluate(([width,gap])=>{
            const b=document.activeElement
            if(b.textContent.trim()!=='After')throw Error(b.outerHTML)
            document.querySelector('#links').style.width=width+'px'
            b.style.marginTop=(gap-50)+'px'
            const a=document.querySelector('#links').lastElementChild.getBoundingClientRect()
            const r=b.getBoundingClientRect()
            return [a.x,a.y,a.width,a.height,r.x,r.y,r.width,r.height]
          },[width,gap])
          await settle(page)
          if(pixels){
            await page.screenshot({path:root+'/'+scale+'-'+gap+'.png'})
          }else await page.screenshot()
          const visible=[]
          for(const l of layers.filter(l=>l.drawsContent&&l.transform)){
            const reasons=await cdp.send('LayerTree.compositingReasons',{layerId:l.layerId})
            visible.push([l.width,l.height,...l.transform.slice(12,14),reasons.compositingReasonIds])
          }
          data.push({width,gap,dims,visible,split,sizes})
        }
        console.log(scale,width,data.filter(x=>x.width===width).map(x=>x.visible.length).join(''))
      }
      fs.writeFileSync(root+'/'+scale+'.json',JSON.stringify({version,browser:browser.version(),scale,data},null,2))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
