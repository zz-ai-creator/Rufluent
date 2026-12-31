import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,Tag,InteractionTag,InteractionTagPrimary,InteractionTagSecondary,
  webDarkTheme,webLightTheme} from '@fluentui/react-components'

const custom={spacingHorizontalXXS:'5px',spacingHorizontalXS:'7px',spacingHorizontalSNudge:'9px',spacingHorizontalS:'12px'}
const row={display:'flex',gap:16,alignItems:'center'}
const tile=<span className="tile" style={{display:'block',width:12,height:12,background:'#35979c'}}/>
function Page(){
  const [step,next]=React.useReducer(n=>(n+1)%4,0)
  const base=window.dark?webDarkTheme:webLightTheme
  return <FluentProvider theme={step===1||step===2?{...base,...custom}:base} dir={step>=2?'rtl':'ltr'}
      style={{display:'flex',flexDirection:'column',gap:12,height:'100vh',padding:16,boxSizing:'border-box'}}>
    <button style={{width:96,height:32,alignSelf:'center'}} onClick={next}>Next</button>
    {['medium','small','extra-small'].map((size,i)=>{
      const m='MSX'[i]
      return <div key={size} style={row}>
        <Tag size={size}>{m} Plain</Tag>
        <Tag size={size} dismissible>{m} Clear</Tag>
        <Tag size={size} icon={tile}>{m} Icon</Tag>
        <Tag size={size} dismissible media={tile}>{m} Media</Tag>
        <InteractionTag size={size}><InteractionTagPrimary icon={tile}>{m} Open</InteractionTagPrimary></InteractionTag>
        <InteractionTag size={size}>
          <InteractionTagPrimary hasSecondaryAction media={tile}>{m} Split</InteractionTagPrimary>
          <InteractionTagSecondary aria-label={'Remove '+m}/>
        </InteractionTag>
      </div>
    })}
    <div style={row}><Tag dismissible secondaryText="Notes">Details</Tag></div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
