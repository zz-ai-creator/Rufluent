import React from 'react'
import {createRoot} from 'react-dom/client'
import {
  FluentProvider, webLightTheme, webDarkTheme, Title1, Body1, Button,
  Carousel, CarouselViewport, CarouselSlider, CarouselCard, CarouselButton,
  Menu, MenuTrigger, MenuButton, MenuPopover, MenuList, MenuItem,
  TeachingPopover, TeachingPopoverTrigger, TeachingPopoverSurface, TeachingPopoverBody
} from '@fluentui/react-components'

function ReviewPages() {
  const topics = ['Overview', 'Accessibility', 'Next steps']
  const [index, setIndex] = React.useState(0)
  const [help, setHelp] = React.useState(false)
  const column = {display:'flex', flexDirection:'column'}
  return <FluentProvider theme={window.dark ? webDarkTheme : webLightTheme} style={{minHeight:'100vh'}}>
    <div style={{...column, padding:48, gap:24}}>
      <Title1>Design review</Title1>
      <Carousel activeIndex={index} onActiveIndexChange={(_,d)=>setIndex(d.index)}
                groupSize={1} style={{...column, gap:24}}>
        <CarouselViewport><CarouselSlider>
          {topics.map((name,i)=><CarouselCard key={name} style={{flexBasis:'100%'}}>
            <Body1>{i+1} of 3. {name}</Body1>
          </CarouselCard>)}
        </CarouselSlider></CarouselViewport>
        <div style={{display:'flex', alignItems:'center', gap:12}}>
          <CarouselButton navType="prev" aria-label="Previous topic"/>
          <CarouselButton navType="next" aria-label="Next topic"/>
          <Menu>
            <MenuTrigger disableButtonEnhancement><MenuButton>Jump to</MenuButton></MenuTrigger>
            <MenuPopover><MenuList aria-label="Topics">
              {topics.map((name,i)=><MenuItem key={name} onClick={()=>setIndex(i)}>{name}</MenuItem>)}
            </MenuList></MenuPopover>
          </Menu>
          <TeachingPopover open={help} onOpenChange={(_,d)=>setHelp(d.open)}>
            <TeachingPopoverTrigger disableButtonEnhancement><Button>Page help</Button></TeachingPopoverTrigger>
            <TeachingPopoverSurface aria-label="Choosing a topic">
              <TeachingPopoverBody>Use the arrows to move one page or choose a topic from the menu.</TeachingPopoverBody>
              <Button onClick={()=>setHelp(false)}>Got it</Button>
            </TeachingPopoverSurface>
          </TeachingPopover>
        </div>
      </Carousel>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<ReviewPages/>)
