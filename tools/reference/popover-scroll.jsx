import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button, FluentProvider, Popover, PopoverSurface, PopoverTrigger,
  webDarkTheme, webLightTheme} from '@fluentui/react-components'

function Pane({name, dir, top, size='medium', appearance, positioning='above'}) {
  return <div data-pane={name} style={{width:'50%',height:'100%',overflow:'auto',scrollbarWidth:'none'}}>
    <FluentProvider dir={dir} style={{display:'flex',flexDirection:'column',alignItems:'center',
      boxSizing:'border-box',height:800,paddingTop:top}}>
      <Popover withArrow size={size} appearance={appearance} positioning={positioning}>
        <PopoverTrigger disableButtonEnhancement><Button>{name}</Button></PopoverTrigger>
        <PopoverSurface aria-label={name+' panel'}><Button>Review</Button></PopoverSurface>
      </Popover>
    </FluentProvider>
  </div>
}

createRoot(document.getElementById('app')).render(
  <FluentProvider theme={window.dark?webDarkTheme:webLightTheme} style={{display:'flex',height:'100vh'}}>
    <Pane name="Details" dir="ltr" top={200}/>
    <Pane name="Status" dir="rtl" top={320} size="small" appearance="inverted" positioning="below-start"/>
  </FluentProvider>
)
