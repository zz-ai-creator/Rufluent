import React from 'react'
import {createRoot} from 'react-dom/client'
import {Link,FluentProvider,webDarkTheme,webLightTheme} from '@fluentui/react-components'

window.activations=[]
function example(name,props={}){
  return <Link {...props} onClick={e=>{
    e.preventDefault()
    window.activations.push([name,e.currentTarget.tagName,e.nativeEvent.type,e.defaultPrevented])
  }}>{name}</Link>
}
const target={href:'https://example.org/guide'}
const style={padding:16,display:'flex',flexDirection:'column',alignItems:'flex-start',
  gap:16,height:'100vh',boxSizing:'border-box'}
createRoot(document.getElementById('app')).render(
  <FluentProvider theme={window.dark?webDarkTheme:webLightTheme} style={style}>
    {example('Guide',target)}
    {example('Expand')}
    {example('More',{...target,inline:true})}
    {example('Terms',{...target,appearance:'subtle'})}
    {example('Details',{appearance:'subtle',inline:true})}
    {example('Locked',{...target,disabled:true})}
    {example('Read only',{...target,disabled:true,disabledFocusable:true})}
    {example('Blocked',{disabled:true})}
    {example('Unavailable',{disabledFocusable:true})}
    {example('Finish')}
  </FluentProvider>)
