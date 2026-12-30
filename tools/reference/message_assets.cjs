// Check the exported message bar against the installed Fluent packages.
const fs=require('node:fs')
const assert=require('node:assert/strict')
const React=require('react')
const {renderToStaticMarkup}=require('react-dom/server')
const icons=require('@fluentui/react-icons')
const {webLightTheme,webDarkTheme}=require('@fluentui/react-components')
assert.equal(require('./node_modules/@fluentui/react-components/package.json').version,'9.75.0')
assert.equal(require('./node_modules/@fluentui/react-icons/package.json').version,'2.0.344')
const kit='../../crates/rufluent'
assert.match(fs.readFileSync(kit+'/licenses/fluent-icons.txt','utf8'),/MIT License/)
const view=fs.readFileSync(kit+'/src/RMessageBar.rv','utf8')
const css=view.split('<style scoped>')[1]
const source='node_modules/@fluentui/react-message-bar/lib/components/MessageBar/'
const intents=fs.readFileSync(source+'getIntentIcon.js','utf8')
const styles=fs.readFileSync(source+'useMessageBarStyles.styles.raw.js','utf8')
const tokens=new Set()
function check(selector,prop,key) {
  const [light,dark]=[webLightTheme,webDarkTheme].map(theme=>theme[key])
  assert(light && dark && styles.includes('tokens.'+key),key)
  const body=css.split('\n'+selector+' {')[1]?.split('}')[0]
  assert(body?.includes(prop+'light-dark('+light+','+dark+')'),selector+' '+key)
  tokens.add(key)
}
const entries=[...intents.matchAll(/case '([a-z]+)':[^;]+createElement\((\w+),/g)]
assert.equal(entries.length,4)
for(const [,name,icon] of entries){
  const svg=renderToStaticMarkup(React.createElement(icons[icon]))
  const paths=[...svg.matchAll(/<path d="([^"]+)"/g)]
  assert.equal(paths.length,1)
  assert(svg.includes('viewBox="0 0 20 20"'))
  const pattern=name==='info'?'_':'Some("'+name+'")'
  assert(view.includes(pattern+' => "'+paths[0][1]+'"'),icon)
  if(name==='info'){
    check('.message','background: ','colorNeutralBackground3')
    check('.message','border: 1px solid ','colorNeutralStroke1')
    check('.symbol','color: ','colorNeutralForeground3')
  }else{
    const selector='.message[data-intent="'+name+'"]'
    const prefix='colorStatus'+({error:'Danger',warning:'Warning',success:'Success'})[name]
    check(selector,'background: ',prefix+'Background1')
    check(selector,'border-color: ',prefix+'Border1')
    check(selector+' .symbol','color: ',prefix+'Foreground'+(name==='warning'?3:1))
  }
}
console.log(entries.length,'icon paths,',tokens.size,'theme pairs')
