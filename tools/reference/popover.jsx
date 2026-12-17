import React from 'react'
import {createRoot} from 'react-dom/client'
import {Popover,PopoverTrigger,PopoverSurface,Button,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'

window.events=[]
function Example({label,size,appearance,positioning}){
  return <Popover appearance={appearance} {...(size?{size}:{})} {...(positioning?{positioning}:{})} onOpenChange={(_,data)=>window.events.push([label,data.open])}>
    <PopoverTrigger disableButtonEnhancement><Button>{label}</Button></PopoverTrigger>
    <PopoverSurface>
      <div style={{display:'flex',flexDirection:'column',gap:8,alignItems:'start'}}>
        <span>Details</span><Button>Review</Button>
      </div>
    </PopoverSurface>
  </Popover>
}
createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
    style={{boxSizing:'border-box',height:480,padding:24,display:'flex',flexDirection:'column',alignItems:'start',gap:160}}>
    <div style={{display:'flex',gap:56}}>
      <Example label="Small" size="small" positioning="below-start" appearance="inverted"/>
      <Example label="Medium" positioning="below-start"/>
      <Example label="Large" size="large" positioning="below-start" appearance="brand"/>
      <Button>After</Button>
    </div>
    <div style={{alignSelf:'center'}}><Example label="Default"/></div>
  </FluentProvider>)
