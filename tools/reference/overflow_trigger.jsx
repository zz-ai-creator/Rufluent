import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,AvatarGroup,AvatarGroupItem,AvatarGroupPopover,webDarkTheme,webLightTheme} from '@fluentui/react-components'

const colors={
  colorNeutralForeground1Hover:'#124217',
  colorNeutralBackground1Hover:'#e1ffd7',
  colorNeutralStroke1Hover:'#448216',
  colorNeutralForeground1Pressed:'#411157',
  colorNeutralBackground1Pressed:'#ffe1f6',
  colorNeutralStroke1Pressed:'#821744',
  colorNeutralForeground1Selected:'#14395c',
  colorNeutralBackground1Selected:'#c6ebff',
  colorNeutralStroke1Selected:'#137296',
}
function Page(){
  const [custom,toggle]=React.useReducer(previous=>!previous,false)
  const base=window.dark?webDarkTheme:webLightTheme
  return <FluentProvider theme={custom?{...base,...colors}:base}>
    <div style={{display:'flex',alignItems:'center',flexDirection:'column',gap:160,padding:16,height:320,boxSizing:'border-box'}}>
      <button style={{width:112,height:32}} onClick={toggle}>Theme</button>
      <AvatarGroup aria-label="Writers" size={56}>
        <AvatarGroupPopover count={1}><AvatarGroupItem name="Ada Lovelace"/></AvatarGroupPopover>
      </AvatarGroup>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
