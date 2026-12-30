import React from 'react'
import {createRoot} from 'react-dom/client'
import {Carousel,CarouselViewport,CarouselSlider,CarouselCard,CarouselNavContainer,CarouselNav,
  CarouselAutoplayButton,CarouselNavImageButton,CarouselNavButton,Button,FluentProvider,webDarkTheme,webLightTheme} from '@fluentui/react-components'

function Page() {
  const [log,append]=React.useReducer((s,n)=>s+n,'')
  const cards=['Morning','Noon','Evening']
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{padding:24,display:'flex',flexDirection:'column',alignItems:'flex-start',gap:16}}>
      <Button>Before</Button>
      <Carousel aria-label="Schedule" style={{width:360}} activeIndex={window.fixedIndex} autoplayInterval={window.interval} groupSize={1} circular={window.circular}
        onActiveIndexChange={(_,data)=>append(data.index)}>
        {window.autoplay && <CarouselAutoplayButton aria-label="Rotate"/>}
        <CarouselViewport>
          <CarouselSlider aria-label="Periods">
            {cards.map((name,i)=><CarouselCard key={name} aria-label={name}>
              <div style={{display:'flex',alignItems:'center',justifyContent:'center',height:120,
                  color:'white',background:['#005a9e','#006b5f','#5c2e91'][i]}}>{name}</div>
            </CarouselCard>)}
          </CarouselSlider>
        </CarouselViewport>
        <CarouselNavContainer prev={{'aria-label':'Previous'}} next={{'aria-label':'Next'}}>
          <CarouselNav aria-label="Pages">
            {i=>window.thumbs
              ? <CarouselNavImageButton image={{src:window.thumbs[i]}} aria-label={'Show '+cards[i]}/>
              : <CarouselNavButton aria-label={'Show '+cards[i]}/>}
          </CarouselNav>
        </CarouselNavContainer>
      </Carousel>
      <Button>After</Button>
      <span id="log">History {log}.</span>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
