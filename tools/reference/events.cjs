const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const cases=JSON.parse(fs.readFileSync('../../examples/events/actions.json'))
const code=require('esbuild').buildSync({entryPoints:['events.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try{
    for(const [name,actions] of Object.entries(cases)){
      const p=await browser.newPage({viewport:{width:640,height:360}})
      await p.setContent('<body style="margin:0"><main></main></body>')
      await p.addScriptTag({content:code})
      await p.waitForSelector('input')
      const steps=report.cases[name]=[]
      for(const action of actions){
        const [[op,label]]=Object.entries(action)
        if(op==='key' && label.codePointAt(0)>127) await p.keyboard.insertText(label)
        else if(op==='key') await p.keyboard.press(label)
        else {
          const target=p.getByRole(label==='Name'?'textbox':'button',{name:label,exact:true})
          const box=await target.boundingBox()
          await p.mouse.move(box.x+box.width/2,box.y+box.height/2)
          if(op==='press'||op==='click') await p.mouse.down()
          if(op==='release'||op==='click') await p.mouse.up()
        }
        const snapshot=await p.evaluate(()=>({
          value:document.querySelector('input').value,
          events:window.historyLog,
          focus:document.activeElement===document.body?null:document.activeElement.getAttribute('aria-label')||document.activeElement.innerText
        }))
        steps.push({action,...snapshot})
      }
      await p.close()
    }
    const probe=await browser.newPage()
    await probe.setContent('<main></main>')
    await probe.addScriptTag({content:code})
    const button=probe.getByRole('button',{name:'Save',exact:true})
    const bounds=await button.boundingBox()
    const x=bounds.x+bounds.width/2, y=bounds.y+bounds.height/2
    report.movement=[]
    for(const [dx,back] of [[0,false],[3,false],[4,false],[16,false],[64,false],[64,true]]){
      await probe.evaluate(()=>window.historyLog=[])
      await probe.mouse.move(x,y)
      await probe.mouse.down()
      await probe.mouse.move(x+dx,y)
      if(back) await probe.mouse.move(x,y)
      await probe.mouse.up()
      report.movement.push({dx,back,events:await probe.evaluate(()=>window.historyLog)})
    }
    await probe.close()
    assert.deepEqual(report.cases.keyboard.at(-1).events,['Save','Save','Send','Send'])
    assert.deepEqual(report.cases.cancel.at(-1).events,[])
    assert.deepEqual(report.cases.disabled.at(-1).events,[])
    assert.equal(report.cases.typing.at(-1).value,'a')
    assert.equal(report.cases.unicode.at(-1).value,'文あ')
    fs.mkdirSync('../../.local/m10',{recursive:true})
    fs.writeFileSync('../../.local/m10/events-react.json',JSON.stringify(report,null,2))
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
