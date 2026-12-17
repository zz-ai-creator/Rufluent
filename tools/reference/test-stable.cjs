// Deliberately vary one real browser frame. No native reference is consulted.
const assert=require('node:assert/strict')
const fs=require('node:fs')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
async function test(){
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    const page=await browser.newPage({viewport:{width:32,height:32}})
    const folder='../../.local/m10/frames'
    fs.mkdirSync(folder,{recursive:true})
    const target=fs.mkdtempSync(folder+'/negative-')+'/rejected.png'
    let frame=0
    const probe={
      evaluate:fn=>page.evaluate(fn),
      async screenshot(){
        await page.evaluate(changed=>document.body.style.background=changed?'#111':'#101010',++frame===3)
        return page.screenshot()
      }
    }
    await assert.rejects(capture(probe,target),error=>{
      const record=JSON.parse(error.message.split('Unstable Web capture: ')[1])
      assert.equal(record.hashes.length,5)
      assert.equal(new Set(record.hashes).size,2)
      assert.notEqual(record.hashes[1],record.hashes[2])
      for(const hash of record.hashes) assert.ok(fs.existsSync(folder+'/'+hash+'.png'))
      return true
    })
    assert.ok(!fs.existsSync(target))
    console.log('Rejected a one-level color change on frame three. Preserved all five frame references.')
  }finally{await browser.close()}
}
test().catch(error=>{console.error(error);process.exitCode=1})
