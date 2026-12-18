const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['accordion.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try{
    for(const reducedMotion of ['no-preference','reduce']){
      const page=await browser.newPage({viewport:{width:360,height:360},reducedMotion})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(()=>{window.scheme='light';window.multiple=false})
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Accordion')
      await require('./stable.cjs').settle(page)
      const trace=[]
      for(const label of ['Advanced','Account','Display']){
        const effects=await page.evaluate(async label=>{
          const button=[...document.querySelectorAll('button')].find(el=>el.innerText===label)
          const seen=new Set(),effects=[]
          button.click()
          for(let frame=0;frame<5;frame++){
            await new Promise(requestAnimationFrame)
            for(const animation of document.getAnimations()){
              if(seen.has(animation)) continue
              seen.add(animation)
              const effect=animation.effect
              const target=effect.target
              const item=target.closest('.fui-AccordionItem')
              const {duration,easing,delay,fill}=effect.getTiming()
              const frames=effect.getKeyframes().map(({computedOffset,offset,composite,...frame})=>({at:computedOffset,...frame}))
              effects.push({item:item?.querySelector('button').innerText,element:target.tagName,duration,easing,delay,fill,frames})
            }
          }
          return effects
        },label)
        await require('./stable.cjs').settle(page)
        const expanded=await page.locator('button[aria-expanded=true]').allInnerTexts()
        trace.push({label,effects,expanded})
      }
      report.cases[reducedMotion]=trace
      {
        const group=reducedMotion==='reduce'?'reducedSamples':'samples'
        report[group]=[]
        for(const label of ['Display','Display']){
          const samples=await page.evaluate(async ({label,times})=>{
            const buttons=[...document.querySelectorAll('button')]
            const trigger=buttons.find(el=>el.innerText===label)
            const next=buttons.find(el=>el.innerText==='Offline')
            const item=trigger.closest('.fui-AccordionItem')
            trigger.click()
            const effects=new Set()
            for(let i=0;i<4;i++){
              await new Promise(requestAnimationFrame)
              for(const effect of item.getAnimations({subtree:true})){
                if(!effects.has(effect)) effect.pause()
                effects.add(effect)
              }
            }
            if(!effects.size) throw Error('No panel animations')
            const rows=[]
            for(const time of times){
              for(const effect of effects) effect.currentTime=time
              await new Promise(requestAnimationFrame)
              const button=trigger.getBoundingClientRect()
              const height=next.getBoundingClientRect().top-button.bottom
              const panel=item.querySelector('.fui-AccordionPanel')
              const opacity=panel?Number(getComputedStyle(panel).opacity):0
              rows.push({time,height,opacity})
            }
            for(const effect of effects) effect.finish()
            return rows
          },{label,times:reducedMotion==='reduce'?[0,1,50,100,200]:[0,50,100,150,200]})
          report[group].push(samples)
          await require('./stable.cjs').settle(page)
        }
      }
      await page.close()
    }
    fs.writeFileSync('../../target/accordion-motion.json',JSON.stringify(report,null,2)+'\n')
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
