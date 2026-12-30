import React from 'react'
import {createRoot} from 'react-dom/client'
import {
  Button, Carousel, CarouselViewport, CarouselSlider, CarouselCard, CarouselNavContainer,
  CarouselNav, CarouselNavButton, FluentProvider, webLightTheme, webDarkTheme
} from '@fluentui/react-components'

const names = ['One', 'Two', 'Three', 'Four']
const widths = [148, 184, 212, 172]
const fills = ['#005a9e', '#006b5f', '#5c2e91', '#8a2d0f']

function Page() {
  const [dir, change] = React.useState('ltr')
  const [history, append] = React.useReducer((s, n) => s + n, '')
  return <FluentProvider theme={window.dark ? webDarkTheme : webLightTheme} dir={dir}>
    <div style={{display:'flex', flexDirection:'column', padding:24, gap:16}}>
      <Button style={{alignSelf:'center'}} onClick={() => change(dir === 'ltr' ? 'rtl' : 'ltr')}>Switch</Button>
      <Carousel aria-label="Schedule" groupSize={1} onActiveIndexChange={(_, data) => append(data.index)}>
        <CarouselViewport>
          <CarouselSlider aria-label="Periods" style={{gap:12}}>
            {names.map((name, i) =>
              <CarouselCard key={name} aria-label={name} autoSize>
                <div style={{display:'flex', alignItems:'center', justifyContent:'center', height:96,
                  width:widths[i], color:'white', background:fills[i]}}>{name}</div>
              </CarouselCard>
            )}
          </CarouselSlider>
        </CarouselViewport>
        <CarouselNavContainer prev={{'aria-label':'Previous'}} next={{'aria-label':'Next'}}>
          <CarouselNav aria-label="Pages">
            {i => <CarouselNavButton aria-label={'Show '+names[i]}/>}
          </CarouselNav>
        </CarouselNavContainer>
      </Carousel>
      <span id="log">History {history}.</span>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
