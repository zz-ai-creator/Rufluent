const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code = require('esbuild').buildSync({entryPoints:['events.jsx'],bundle:true,write:false}).outputFiles[0].text

async function run(){
  const root = fs.mkdtempSync('../../target/rust/events-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const page = await browser.newPage({viewport:{width:680,height:400},deviceScaleFactor:scale})
      await page.setContent('<!doctype html><body style="margin:0">')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('#name')
      await page.evaluate(()=>{
        window.propagation=[]
        for(const el of document.querySelectorAll('input,textarea')){
          const root=el.parentElement
          for(const [node,phase] of [[root,'root'],[document.querySelector('#form'),'form'],[document.body,'body']]){
            for(const type of ['input','change']) node.addEventListener(type,event=>{
              if(event.target!==el) return
              window.propagation.push([el.id,event.type,phase,event.constructor.name,
                event.currentTarget===node,event.bubbles,event.cancelable,event.target.value])
            })
          }
        }
        for(const element of document.querySelectorAll('input')){
          element.addEventListener('beforeinput',event=>{
            if(event.data==='X') event.preventDefault()
            window.trace.push(['before',event.target.id,event.data,event.defaultPrevented])
          })
          for(const type of ['input','change']) element.addEventListener(type,event=>{
            window.trace.push([type,event.target.id,event.target.value])
          })
        }
      })
      const expected=[]
      const key = k=>page.keyboard.press(k)
      const edit = async(id,char,attempt,display)=>{
        await page.keyboard.type(char)
        expected.push(['before',id,char,char==='X'])
        if(char!=='X') expected.push(['input',id,attempt],['component','input',id,attempt,attempt])
        const actual = await page.locator('#'+id).evaluate(el=>[el.value,el.selectionStart,el.selectionEnd])
        assert.deepEqual(actual,[display,display.length,display.length])
      }
      await key('Tab')
      await edit('name','X','','')
      await edit('name','A','A','A')
      await edit('name','X','A','A')
      await edit('name','B','AB','AB')
      await key('Tab')
      expected.push(['change','name','AB'])
      await key('Enter')
      await page.getByRole('button',{name:'Save'}).click()
      expected.push(['save','click'],['save','click'])
      await key('Shift+Tab')
      await key('Tab')
      await key('Tab')
      for(const char of 'xy'){
        await key('End')
        await edit('rejected',char,'Base'+char,'Base')
      }
      await key('Shift+Tab')
      const box=await page.getByRole('button',{name:'Locked'}).boundingBox()
      await page.mouse.click(box.x+box.width/2,box.y+box.height/2)
      const trace=await page.evaluate(()=>window.trace)
      fs.writeFileSync(root+'/'+theme+'-'+scale+'.json',JSON.stringify({version,browser:browser.version(),trace},null,2))
      assert.deepEqual(trace,expected)
      await page.evaluate(()=>{
        window.lines=[]
        window.commits=[]
        document.body.addEventListener('change',event=>{
          if(event.target.id==='memo') window.commits.push([event.type,event.bubbles,event.cancelable,event.target.value])
        })
        const memo=document.querySelector('#memo')
        for(const type of ['beforeinput','input']) memo.addEventListener(type,event=>{
          if(type==='beforeinput' && event.inputType==='insertLineBreak' && memo.value.includes('\n')){
            event.preventDefault()
          }
          window.lines.push([type,event.inputType,event.data,event.cancelable,event.defaultPrevented,memo.value])
        })
      })
      await page.locator('#memo').focus()
      await page.keyboard.type('A')
      await key('Enter')
      await page.keyboard.type('B')
      await key('Enter')
      const selection=await page.locator('#memo').evaluate(el=>[el.value,el.selectionStart,el.selectionEnd])
      assert.deepEqual(selection,['A\nB',3,3])
      await page.keyboard.type('C')
      const lines=await page.evaluate(()=>window.lines)
      fs.writeFileSync(root+'/'+theme+'-'+scale+'-lines.json',JSON.stringify(lines,null,2))
      assert.deepEqual(lines,[
        ['beforeinput','insertText','A',true,false,''],
        ['input','insertText','A',false,false,'A'],
        ['beforeinput','insertLineBreak',null,true,false,'A'],
        ['input','insertLineBreak',null,false,false,'A\n'],
        ['beforeinput','insertText','B',true,false,'A\n'],
        ['input','insertText','B',false,false,'A\nB'],
        ['beforeinput','insertLineBreak',null,true,true,'A\nB'],
        ['beforeinput','insertText','C',true,false,'A\nB'],
        ['input','insertText','C',false,false,'A\nBC']
      ])
      const commits=await page.locator('#memo').evaluate(el=>{
        const counts=[window.commits.length]
        el.blur()
        counts.push(window.commits.length)
        el.focus()
        el.blur()
        counts.push(window.commits.length)
        return {counts,events:window.commits}
      })
      fs.writeFileSync(root+'/'+theme+'-'+scale+'-commits.json',JSON.stringify(commits,null,2))
      assert.deepEqual(commits,{counts:[0,1,1],events:[['change',true,false,'A\nBC']]})
      const propagation=await page.evaluate(()=>window.propagation)
      fs.writeFileSync(root+'/'+theme+'-'+scale+'-propagation.json',JSON.stringify(propagation,null,2))
      const expectedDOM=trace.filter(([kind])=>['input','change'].includes(kind))
      for(const [kind,,,,,value] of lines) if(kind==='input') expectedDOM.push(['input','memo',value])
      expectedDOM.push(['change','memo',commits.events[0][3]])
      assert.deepEqual(propagation,expectedDOM.flatMap(([kind,id,value])=>
        ['root','form','body'].map(phase=>[id,kind,phase,kind==='input'?'InputEvent':'Event',true,true,false,
          id==='rejected' && phase==='body' ? 'Base' : value])))
      await page.close()
    }
  } finally {await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
