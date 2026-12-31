import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,AvatarGroup,AvatarGroupItem,AvatarGroupPopover,ColorSlider,webDarkTheme,webLightTheme} from '@fluentui/react-components'

const colors={colorNeutralBackground1:'#f6e3c1',colorNeutralBackground2:'#008866'}
function Page(){
  const [custom,toggle]=React.useReducer(previous=>!previous,true)
  const base=window.dark?webDarkTheme:webLightTheme
  return <FluentProvider theme={custom?{...base,...colors}:base} style={{height:272,boxSizing:'border-box',
    display:'flex',flexDirection:'column',gap:16,padding:'16px 32px'}}>
    <button style={{width:112,height:32}} onClick={toggle}>Theme</button>
    {[[32,'Readers',4],[56,'Writers',12]].map(([size,title,count])=>
      <AvatarGroup key={title} aria-label={title} layout="stack" size={size}>
        <AvatarGroupItem name="Ada Lovelace"/>
        <AvatarGroupItem name="Grace Hopper"/>
        <AvatarGroupPopover count={count}><AvatarGroupItem name="Alan Turing"/></AvatarGroupPopover>
      </AvatarGroup>)}
    <ColorSlider aria-label="Hue"/>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
