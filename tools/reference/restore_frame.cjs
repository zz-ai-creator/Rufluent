// Diagnostic only. Keep normal Chrome raster settings and save both states.
const assert=require('node:assert/strict')
const {capture,settle}=require('./stable.cjs')

module.exports=async function restoreFrame(page,path,options){
  if(process.argv.length===5 && !path.endsWith('-'+Number(process.argv[4])+'.png')){
    return capture(page,path,options)
  }
  await capture(page,path.replace(/\.png$/,'.before.png'),options)
  const active=await page.evaluateHandle(()=>document.activeElement)
  const markup=await page.evaluate(()=>document.documentElement.outerHTML)
  const style=await page.addStyleTag({content:'html{opacity:0!important}'})
  try{
    await settle(page)
    await page.screenshot({caret:options.caret})
  }finally{
    await style.evaluate(el=>el.remove())
  }
  const hashes=await capture(page,path,options)
  assert(await page.evaluate(el=>el===document.activeElement,active))
  assert.equal(await page.evaluate(()=>document.documentElement.outerHTML),markup)
  await active.dispose()
  return hashes
}
