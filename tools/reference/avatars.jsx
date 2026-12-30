import React from 'react'
import {createRoot} from 'react-dom/client'
import {Avatar,FluentProvider,webDarkTheme,webLightTheme} from '@fluentui/react-components'
import groups from './avatars.json'
createRoot(document.body).render(
  <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',boxSizing:'border-box',height:'100vh',padding:16,gap:16}}>
    {groups.map((group,index)=><div key={index} style={{display:'flex',alignItems:'center',gap:16}}>
      {group.map(({image,...props})=><Avatar key={props.name} {...props}
        image={image?{src:image==='./bands.svg'?window.bands:'data:image/png;base64,broken'}:undefined}/>)}
    </div>)}
  </FluentProvider>)
