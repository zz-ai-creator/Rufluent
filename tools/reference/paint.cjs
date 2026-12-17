const fs = require('node:fs')
const {chromium} = require('playwright-core')
const custom = process.argv.includes('--border')
const dir = '../../.local/m10/'+(custom?'paint-border':'paint')
const css = fs.readFileSync('../../examples/probes/'+(custom?'PaintBorder':'Paint')+'.ruvue','utf8').split('<style scoped>')[1].split('</style>')[0]
fs.mkdirSync(dir,{recursive:true})
async function run(){
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    let page = await browser.newPage({viewport:{width:240,height:112}})
    const markup = ('<style>*{box-sizing:border-box}body{margin:0}'+css+'</style>'+
      '<body class="page"><div tabindex="0" class="box">Action</div><input class="editor" value="Alex"></body>')
    await page.setContent(markup)
    const styles = {}
    async function shot(state){
      styles[state] = await page.locator('.box').evaluate(node=>{
        const s=getComputedStyle(node)
        return {border:s.borderBottomColor,outline:s.outline,focusVisible:node.matches(':focus-visible')}
      })
      await page.screenshot({path:dir+'/'+state+'-web.png'})
    }
    await shot('rest')
    await page.keyboard.press('Tab')
    await shot('focus')
    await page.mouse.move(64,32)
    await page.mouse.down()
    await shot('press')
    await page.mouse.up()
    await page.close()
    page = await browser.newPage({viewport:{width:240,height:112}})
    await page.setContent(markup)
    await page.mouse.move(64,32)
    await page.mouse.down()
    await shot('direct')
    await page.mouse.up()
    fs.writeFileSync(dir+'/styles.json',JSON.stringify(styles))
    fs.writeFileSync(dir+'/version.json',JSON.stringify(browser.version()))
  } finally {await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
