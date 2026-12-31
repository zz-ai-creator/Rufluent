import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,TabList,Tab} from '@fluentui/react-components'

const custom={
  spacingHorizontalXXS:'5px',spacingHorizontalSNudge:'10px',spacingHorizontalS:'12px',
  spacingHorizontalMNudge:'14px',spacingHorizontalM:'18px',
  spacingVerticalNone:'2px',spacingVerticalXXS:'4px',spacingVerticalXS:'7px',
  spacingVerticalSNudge:'10px',spacingVerticalS:'13px',spacingVerticalMNudge:'16px',
  spacingVerticalM:'18px',spacingVerticalL:'21px',
}
const stack={display:'flex',flexDirection:'column',gap:12}
function Column({size}){
  return <div style={{...stack,width:292}}>
    {['row','column','round','stack'].map((id,i)=>{
      const name=size+'-'+id
      const appearance=['transparent','transparent','subtle-circular','filled-circular'][i]
      return <TabList key={id} aria-label={name} size={size} appearance={appearance}
          vertical={i%2===1} defaultSelectedValue="home">
        <Tab value="home" aria-label={name+'-Home'} icon={
          <svg width="100%" height="100%" viewBox="0 0 20 20"><path fill="currentColor" d="M4 4H16V16H4Z"/></svg>}>Home</Tab>
        <Tab value="files" aria-label={name+'-Files'}>Files</Tab>
      </TabList>
    })}
  </div>
}
function Page(){
  const [step,next]=React.useReducer(n=>(n+1)%4,0)
  const base=window.dark?webDarkTheme:webLightTheme
  return <FluentProvider theme={step===1||step===2?{...base,...custom}:base} dir={step>=2?'rtl':'ltr'}
      style={{...stack,height:'100vh',padding:12,boxSizing:'border-box'}}>
    <div style={{display:'flex',gap:12}}>
      {['small','medium','large'].map(size=><Column size={size} key={size}/>)}
    </div>
    <button style={{width:96,height:32}} onClick={next}>Next</button>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
