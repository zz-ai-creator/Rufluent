import React from 'react'
import {createRoot} from 'react-dom/client'
import {CompoundButton,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'

window.actions=[]
const icon=<span style={{display:'block',background:'#107c10',width:40,height:40}}/>
function sample(label,secondaryContent,props={}){
  return <CompoundButton {...props} secondaryContent={secondaryContent}
    onClick={()=>window.actions.push(label)}>{label}</CompoundButton>
}
createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',alignItems:'start',gap:8,padding:16,minHeight:640,boxSizing:'border-box'}}>
    {sample('Create','Blank document')}
    {sample('Locked','Unavailable',{disabled:true})}
    {sample('Import','From disk',{appearance:'primary',icon})}
    {sample('Small','Compact',{size:'small',shape:'square'})}
    {sample('Large','More information',{size:'large',icon,iconPosition:'after'})}
    {sample('Outline','Secondary text',{appearance:'outline'})}
    {sample('Subtle','More details',{appearance:'subtle'})}
    {sample('Transparent','Learn more',{appearance:'transparent'})}
  </FluentProvider>)
