import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,ProgressBar,webDarkTheme,webLightTheme} from '@fluentui/react-components'
const items=[
  {value:0},{value:.25,color:'success',thickness:'large'},
  {value:64,max:100,color:'warning',shape:'square'},
  {value:3,max:2,color:'error',thickness:'large'},
  {value:-1},{value:.5,max:0,shape:'square',thickness:'large'},
  {value:.01},{value:1},{thickness:'large',color:'error'}
]
createRoot(document.body).render(
  <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',boxSizing:'border-box',height:'100vh',padding:16,gap:16}}>
    {items.map((props,i)=><ProgressBar key={i} aria-label={'Task '+i} {...props}/>)}
  </FluentProvider>)
