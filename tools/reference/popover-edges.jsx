import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,Button,Popover,PopoverTrigger,PopoverSurface,webLightTheme,webDarkTheme} from '@fluentui/react-components'

function Edge({dir,at,name,size='medium',appearance,positioning='above'}){
  return <FluentProvider dir={dir} style={{display:'flex',flexDirection:'column',alignItems:'center',
      justifyContent:at,width:144}}>
    <Popover withArrow size={size} appearance={appearance} positioning={positioning}>
      <PopoverTrigger disableButtonEnhancement><Button>{name}</Button></PopoverTrigger>
      <PopoverSurface aria-label={name+' panel'}>
        <Button>Review</Button>
      </PopoverSurface>
    </Popover>
  </FluentProvider>
}

function Page(){
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
      style={{display:'flex',height:'100vh',padding:12,boxSizing:'border-box'}}>
    <Edge name="Details" dir="ltr" at="flex-start"/>
    <Edge name="Status" dir="rtl" at="flex-end" size="small" appearance="inverted" positioning="below-start"/>
    <Edge name="Share" dir="rtl" at="center" size="large" appearance="brand" positioning="after-top"/>
    <Edge name="Options" dir="ltr" at="center" positioning="after-top"/>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
