const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['variants.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try{
    for(const size of ['small','medium','large']) for(const affixes of [false,true]){
      const page=await browser.newPage({viewport:{width:360,height:440}})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(f=>window.fixture=f,{size,affixes,label:'Alex',mode:'Auto'})
      await page.addScriptTag({content:code})
      await page.waitForSelector('input')
      await page.evaluate(()=>document.fonts.ready)
      const boxes=await page.evaluate(()=>{
        const results={}
        for(const node of document.querySelectorAll('.fui-Input,.fui-Input > *,select,.fui-Select__icon')){
          const css=getComputedStyle(node)
          const {x,y,width,height}=node.getBoundingClientRect()
          const name=typeof node.className==='string'?node.className.split(' ')[0]:node.tagName
          results[name]={x,y,width,height,...Object.fromEntries(['fontFamily','fontWeight','fontSize',
            'lineHeight','padding','gap','borderWidth','boxSizing'].map(k=>[k,css[k]]))}
        }
        return results
      })
      assert.ok(boxes['fui-Input__input'] && boxes['fui-Select__select'])
      report.cases[size+(affixes?'Affixes':'Plain')]=boxes
      console.log(size,affixes,Object.entries(boxes).map(([n,b])=>[n,b.padding,b.fontSize,b.lineHeight]))
      await page.close()
    }
    fs.writeFileSync('../../catalog/field-boxes.json',JSON.stringify(report,null,2)+'\n')
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
