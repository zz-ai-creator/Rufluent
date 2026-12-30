import React from 'react'
import {createRoot} from 'react-dom/client'
import {
  Button, FluentProvider, MessageBarActions, SplitButton, ToolbarButton, webDarkTheme, webLightTheme,
} from '@fluentui/react-components'

const stack = {display:'flex', flexDirection:'column'}
const icon = <svg width="1em" height="1em" viewBox="0 0 20 20" aria-hidden="true">
  <path fill="currentColor" d="M4 4H16V16H4Z"/>
</svg>

const cases = [
  ["Save", {}],
  ["Export", {"appearance": "primary"}],
  ["Small", {"size": "small"}],
  ["Large", {"size": "large"}],
  ["Round", {"shape": "circular"}],
  ["Square", {"shape": "square"}],
  ["Outline", {"appearance": "outline"}],
  ["Subtle", {"appearance": "subtle"}],
  ["Clear", {"appearance": "transparent"}],
  ["Locked", {"disabled": true}],
  ["Publish", {"appearance": "primary", "disabled": true}],
  ["Pin", {}],
]

const wrappingCases = [
  ['إعدادات مساحة العمل المشتركة للفريق', {}],
  ['שיתוף מסמכי הפרויקט עם הצוות שלי', {size:'small', appearance:'primary', icon}],
  ['Manage project notifications', {icon}],
  ['גישה לקבצים ולתיקיות משותפים', {size:'large', icon}],
  ['تصدير التقارير الشهرية بصيغة PDF', {appearance:'subtle', icon, iconPosition:'after'}],
  ['מסמכים שנערכו לאחרונה (2026)', {disabled:true}],
  ['ملفات', {}],
]

function Column() {
  if (window.primaryOnly) {
    const Control = window.toolbarLabels ? ToolbarButton : Button
    const commands = window.toolbarLabels ? [
      ...wrappingCases.map(([name,{size,...props}])=>[name,{...props,vertical:!!size}]),
      ['عرض خيارات المستند المشترك', {icon,vertical:true,iconPosition:'after'}],
      ['Stack', {icon,vertical:true}],
    ] : wrappingCases
    return <div data-column="" style={{...stack,alignItems:'flex-start',width:224,gap:12}}>
      {commands.map(([name,props])=><Control key={name} {...props}
        style={name==='ملفات'||name==='Stack'?undefined:{width:200}}>{name}</Control>)}
    </div>
  }
  return <div data-column="" style={{...stack, alignItems:'flex-start', width:224, gap:12}}>
    {(window.wrapping ? wrappingCases : cases).map(([name,props])=><SplitButton key={name}
      icon={name==='Pin'?icon:undefined} {...props} menuButton={{'aria-label':name+' options'}}>{name}</SplitButton>)}
  </div>
}

function Commands() {
  return window.messageActions ? <MessageBarActions><Column/></MessageBarActions> : <Column/>
}

function Samples(){
  const [rtl,reverse]=React.useState(false)
  return <FluentProvider dir={rtl?'rtl':'ltr'} theme={window.dark?webDarkTheme:webLightTheme}
    style={{...stack,gap:16,padding:20,boxSizing:'border-box',height:'100vh'}}>
    <div dir="ltr" style={{display:'flex'}}><Button onClick={()=>reverse(!rtl)}>Reverse</Button></div>
    <div style={{display:'flex',gap:24,alignItems:'flex-start'}}>
      <Commands/>
      <div dir="ltr"><Commands/></div>
      <div dir="rtl"><Commands/></div>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Samples/>)
