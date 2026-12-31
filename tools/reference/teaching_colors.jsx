import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,Button,TeachingPopover,TeachingPopoverTrigger,TeachingPopoverHeader,
  TeachingPopoverSurface,TeachingPopoverFooter,TeachingPopoverCarousel,TeachingPopoverCarouselCard,
  TeachingPopoverCarouselNav,TeachingPopoverCarouselNavButton,webDarkTheme,webLightTheme} from '@fluentui/react-components'

const colors={colorBrandBackground:'#85315c',colorBrandForeground1:'#062769',colorCompoundBrandForeground1Hover:'#751860',
  colorCompoundBrandForeground1Pressed:'#006442',colorNeutralForegroundOnBrand:'#f2f4a6'}
function Page(){
  const [custom,toggle]=React.useReducer(previous=>!previous,false)
  const base=window.dark?webDarkTheme:webLightTheme
  return <FluentProvider theme={custom?{...base,...colors}:base}>
    <div style={{display:'flex',flexDirection:'column',alignItems:'center',gap:24,paddingTop:216}}>
      <TeachingPopover appearance="brand">
        <TeachingPopoverTrigger disableButtonEnhancement><Button>Learn</Button></TeachingPopoverTrigger>
        <TeachingPopoverSurface aria-label="Tips">
          <TeachingPopoverHeader dismissButton={{'aria-label':'Dismiss'}}>Sharing</TeachingPopoverHeader>
          <div style={{display:'flex',justifyContent:'center'}}>
            <TeachingPopoverCarousel defaultValue="A">
              <TeachingPopoverCarouselCard value="A"/>
              <TeachingPopoverCarouselCard value="B"/>
              <TeachingPopoverCarouselNav aria-label="Steps">
                {v=><TeachingPopoverCarouselNavButton aria-label={v}/>}
              </TeachingPopoverCarouselNav>
            </TeachingPopoverCarousel>
          </div>
          <TeachingPopoverFooter primary="Try it" secondary="Later"/>
        </TeachingPopoverSurface>
      </TeachingPopover>
      <button style={{width:112,height:32}} onClick={toggle}>Theme</button>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
