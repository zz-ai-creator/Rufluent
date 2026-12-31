import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Button,ToggleButton,MenuButton,
  ToolbarButton,CompoundButton,BreadcrumbButton,Label} from '@fluentui/react-components'

const custom={
  spacingHorizontalXS:'8px', spacingHorizontalSNudge:'10px', spacingHorizontalS:'12px',
  spacingHorizontalMNudge:'14px', spacingHorizontalM:'18px', spacingHorizontalL:'24px',
  spacingHorizontalXL:'30px',
}
const tile=<svg width="1em" height="1em" viewBox="0 0 20 20"><path fill="currentColor" d="M4 4H16V16H4Z"/></svg>
const stack={display:'flex',flexDirection:'column',gap:12}
function Column({size}){
  return <div className="column" style={{...stack,width:240,alignItems:'flex-start'}}>
    <Button size={size} aria-label="Create">Create project</Button>
    <ToggleButton size={size} aria-label="Pinned" iconPosition="after" icon={tile}>Pin document</ToggleButton>
    <MenuButton size={size} aria-label="Options" icon={tile}>More options</MenuButton>
    <ToolbarButton aria-label="View" icon={tile}>View history</ToolbarButton>
    <CompoundButton size={size} aria-label="Share" icon={tile} secondaryContent="By email">Share</CompoundButton>
    <CompoundButton size={size} aria-label="More" icon={tile}/>
    <BreadcrumbButton aria-label="Home" icon={tile}>Home</BreadcrumbButton>
    <Label size={size} required>Project</Label>
  </div>
}
function Page(){
  const [step,next]=React.useReducer(n=>(n+1)%4,0)
  const base=window.dark?webDarkTheme:webLightTheme
  return <FluentProvider theme={step===1||step===2?{...base,...custom}:base} dir={step>=2?'rtl':'ltr'}
      style={{...stack,height:'100vh',padding:12,boxSizing:'border-box'}}>
    <div style={{display:'flex'}}>
      {['small','medium','large'].map(size=><Column size={size} key={size}/>)}
    </div>
    <button style={{width:96,height:32}} onClick={next}>Next</button>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
