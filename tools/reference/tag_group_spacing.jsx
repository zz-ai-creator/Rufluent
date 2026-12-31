import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Tag,TagGroup,TagPicker,TagPickerGroup} from '@fluentui/react-components'

const custom={spacingHorizontalXS:'14px',spacingHorizontalSNudge:'18px',spacingHorizontalS:'22px',
  spacingVerticalSNudge:'12px',spacingVerticalS:'16px'}
const stack={display:'flex',flexDirection:'column',gap:16}
const names=['Ada','Ben','Cleo','Drew','Finn']
const tags=names.map(name=><Tag key={name} value={name} dismissible={false}>{name}</Tag>)
function Page(){
  const [step,next]=React.useReducer(n=>(n+1)%4,0)
  const base=window.dark?webDarkTheme:webLightTheme
  return <FluentProvider theme={step===1||step===2?{...base,...custom}:base} dir={step>=2?'rtl':'ltr'}
      style={{...stack,height:'100vh',padding:16,boxSizing:'border-box'}}>
    <button style={{width:96,height:32,alignSelf:'center'}} onClick={next}>Next</button>
    <div style={{display:'flex',gap:20}}>
      <div style={{...stack,width:280}}>
        {['extra-small','small','medium'].map(size=>
          <TagGroup key={size} aria-label={'tags-'+size} size={size}>{tags.slice(0,3)}</TagGroup>)}
      </div>
      <div style={{...stack,width:280}}>
        {['medium','large','extra-large'].map(size=>
          <TagPicker key={size} size={size} selectedOptions={names} noPopover>
            <TagPickerGroup aria-label={'picker-'+size}>{tags}</TagPickerGroup>
          </TagPicker>)}
      </div>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
