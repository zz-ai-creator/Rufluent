const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const version = JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const code = require('esbuild').buildSync({entryPoints:['app.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const browser = await chromium.launch({channel:'chrome',headless:true})
  const report = {version,browser:browser.version(),cases:{}}
  try {
    for(const dark of [false,true]) for(const locked of [true,false]){
      const p = await browser.newPage({viewport:{width:360,height:200}})
      await p.setContent('<body style="margin:0"><main></main></body>')
      await p.evaluate(o=>Object.assign(window,o),{dark,locked})
      await p.addScriptTag({content:code})
      await p.waitForSelector('select')
      for(const label of ['Name','Mode']){
        const field = p.getByLabel(label)
        async function capture(state){
          await p.waitForTimeout(300)
          report.cases[[dark?'dark':'light',label,state].join('/')] = await field.evaluate(element=>{
            const wrapper = element.parentElement
            function style(node,pseudo){
              const s=getComputedStyle(node,pseudo)
              return Object.fromEntries(['borderBottom','borderTop','opacity','color','backgroundColor',
                'transform','display','appearance'].map(k=>[k,s[k]]))
            }
            return {wrapper:style(wrapper),after:style(wrapper,'::after'),field:style(element)}
          })
        }
        await capture(locked?'disabled':'rest')
        if(locked) continue
        await field.hover()
        await capture('hover')
        await p.mouse.down()
        await capture('press')
        await p.mouse.up()
        await p.keyboard.press('Escape')
        await p.mouse.move(0,0)
        await field.focus()
        await capture('focus')
        await field.blur()
      }
      await p.close()
    }
    fs.writeFileSync('../../catalog/field-states.json',JSON.stringify(report,null,2)+'\n')
  } finally {await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
