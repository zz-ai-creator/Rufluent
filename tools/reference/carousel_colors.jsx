import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,Carousel,CarouselAutoplayButton,CarouselNav,CarouselNavButton,CarouselViewport,CarouselSlider,CarouselCard,
  TeachingPopoverCarousel,TeachingPopoverCarouselCard,TeachingPopoverCarouselNav,
  TeachingPopoverCarouselNavButton,webDarkTheme,webLightTheme} from '@fluentui/react-components'

const colors={colorNeutralBackgroundAlpha:'rgba(31,108,155,.6)',colorNeutralBackground1Selected:'#fecb72',
  colorNeutralForeground1Selected:'#7c1234',colorBrandBackground:'#811135'}
const line={display:'flex',justifyContent:'center'}
function Page(){
  const [custom,toggle]=React.useReducer(previous=>!previous,false)
  const base=window.dark?webDarkTheme:webLightTheme
  return <FluentProvider theme={custom?{...base,...colors}:base}>
    <div style={{boxSizing:'border-box',display:'flex',flexDirection:'column',gap:24,padding:20,height:224,background:'#b8a778'}}>
      <button style={{width:112,height:32}} onClick={toggle}>Theme</button>
      <Carousel aria-label="Gallery" autoplayInterval={60000}>
        <CarouselAutoplayButton aria-label="Rotate"/>
        <CarouselViewport><CarouselSlider aria-label="Cards">
          {['One','Two'].map(name=><CarouselCard key={name} aria-label={name}>
            <div style={{background:'#345267',height:24}}/>
          </CarouselCard>)}
        </CarouselSlider></CarouselViewport>
        <div style={line}>
          <CarouselNav aria-label="Pages" totalSlides={2}>
            {i=><CarouselNavButton aria-label={['First','Second'][i]}/>}
          </CarouselNav>
        </div>
      </Carousel>
      <div style={line}>
        <TeachingPopoverCarousel defaultValue="A">
          <TeachingPopoverCarouselCard value="A"/>
          <TeachingPopoverCarouselCard value="B"/>
          <TeachingPopoverCarouselNav aria-label="Steps">
            {v=><TeachingPopoverCarouselNavButton aria-label={v}/>}
          </TeachingPopoverCarouselNav>
        </TeachingPopoverCarousel>
      </div>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
