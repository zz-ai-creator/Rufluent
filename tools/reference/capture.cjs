const fs=require('node:fs')
const {chromium}=require('playwright-core')
const crypto=require('node:crypto')
const assert=require('node:assert/strict')
const digest=file=>crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex')
const sourceHashes=()=>Object.fromEntries(['package.json','package-lock.json','app.jsx','capture.cjs','stable.cjs']
  .map(file=>['tools/reference/'+file,digest(file)]))
const sources=sourceHashes()
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const bundle=require('esbuild').buildSync({entryPoints:['app.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
const scale=Number(process.argv[2] || 1)
if(![1,2].includes(scale)) throw Error('Expected scale 1 or 2')
const dir='../../.local/m10'+(scale===2?'/2x':'')
fs.mkdirSync(dir,{recursive:true})
const manifest=dir+'/react-capture.json'
fs.rmSync(manifest,{force:true})
const files={}
async function run(){
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']){
      const result={scale,browser:browser.version(),platform:process.platform,states:{},frames:{}}
      for(const locked of [false,true]){
        const p=await browser.newPage({deviceScaleFactor:scale,viewport:{width:360,height:200}})
        await p.setContent('<body style="margin:0"><main></main></body>')
        await p.evaluate(o=>Object.assign(window,o),{dark:theme==='dark',locked})
        await p.addScriptTag({content:bundle})
        const controls=['button','input','select']
        await p.waitForSelector('select')
        async function capture(state){
          await p.waitForTimeout(300)
          result.states[state]=await p.evaluate(tags=>tags.map(tag=>{
            const node=document.querySelector(tag)
            const box=tag==='button'?node:node.parentElement
            const {x,y,width,height}=box.getBoundingClientRect()
            const {backgroundColor,borderColor,borderRadius,borderBottomColor}=getComputedStyle(box)
            const {fontFamily,fontSize,fontWeight,lineHeight,color}=getComputedStyle(node)
            return {tag,x,y,width,height,backgroundColor,borderColor,borderBottomColor,borderRadius,fontFamily,fontSize,fontWeight,lineHeight,color,focused:node===document.activeElement,disabled:node.disabled,value:node.value}
          }),controls)
          const image=theme+'-react-'+state+'.png'
          result.frames[state]=await require('./stable.cjs').capture(p,dir+'/'+image)
          files[image]=digest(dir+'/'+image)
        }
        result.locale=await p.evaluate(()=>navigator.language)
        result.direction=await p.evaluate(()=>getComputedStyle(document.body).direction)
        if(locked) await capture('disabled')
        else{
          await capture('rest')
          const session=await p.context().newCDPSession(p)
          await session.send('DOM.enable')
          await session.send('CSS.enable')
          const {root}=await session.send('DOM.getDocument')
          result.fonts={}
          result.accessibility={}
          for(const selector of controls){
            const {nodeId}=await session.send('DOM.querySelector',{nodeId:root.nodeId,selector})
            const {nodes}=await session.send('Accessibility.getPartialAXTree',{nodeId,fetchRelatives:false})
            const {role,name,value}=nodes[0]
            result.accessibility[selector]={role:role?.value,name:name?.value,value:value?.value}
            const {fonts}=await session.send('CSS.getPlatformFontsForNode',{nodeId})
            result.fonts[selector]=fonts.map(f=>f.familyName)
          }
          for(const tag of controls){
            await p.keyboard.press('Tab')
            await capture(tag+'-focus')
            assert.equal(result.states[tag+'-focus'].find(c=>c.tag===tag).focused,true)
          }
          await p.evaluate(()=>document.activeElement.blur())
          for(const tag of controls){
            await p.hover(tag)
            await capture(tag+'-hover')
            await p.mouse.down()
            await capture(tag+'-press')
            await p.mouse.up()
            if(tag==='select') await p.keyboard.press('Escape')
            await p.evaluate(()=>document.activeElement.blur())
          }
          await p.fill('input','Ada')
          await p.selectOption('select',{label:'Manual'})
          result.events=await p.evaluate(()=>window.events)
          await capture('changed')
          assert.deepEqual(result.events,['save',['change','Ada'],['change','Manual']])
        }
        await p.close()
      }
      const file=theme+'-react.json'
      fs.writeFileSync(dir+'/'+file,JSON.stringify(result,null,2))
      files[file]=digest(dir+'/'+file)
    }
    assert.deepEqual(sourceHashes(),sources)
    fs.writeFileSync(manifest,JSON.stringify({scale,version,sources,files},null,2))
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
