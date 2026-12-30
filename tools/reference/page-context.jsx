import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Button,CarouselProvider,CarouselNav,CarouselNavButton} from '@fluentui/react-components'
function Page(){
  const [activeIndex,set]=React.useState(0)
  const [history,record]=React.useState('')
  const context={activeIndex,appearance:'flat',circular:false,subscribeForValues:()=>()=>{},
    selectPageByIndex:(_,i)=>{set(i);record(h=>h+i)},resetAutoplay:()=>{}}
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div id="host" style={{padding:20,display:'flex',flexDirection:'column',alignItems:'flex-start',gap:12}}>
      <CarouselProvider value={context}>
        <CarouselNav totalSlides={3} aria-label="Pages">
          {i=><CarouselNavButton aria-label={'Show '+i}/>}
        </CarouselNav>
      </CarouselProvider>
      <Button>{'History '+history+'.'}</Button>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
