import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Button,TeachingPopover,TeachingPopoverTrigger,
  TeachingPopoverSurface,TeachingPopoverHeader,TeachingPopoverTitle,TeachingPopoverBody,
  TeachingPopoverCarousel,TeachingPopoverCarouselCard,TeachingPopoverCarouselFooter,
  TeachingPopoverCarouselNav,TeachingPopoverCarouselNavButton,TeachingPopoverCarouselPageCount} from '@fluentui/react-components'

function Page() {
  const [history,append]=React.useReducer((s,x)=>s+x,'')
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{display:'flex',padding:'320px 0 0',flexDirection:'column',gap:24,alignItems:'center'}}>
      <TeachingPopover appearance={window.brand?'brand':undefined}
        onOpenChange={(_,d)=>append(d.open?'+':'-')}>
        <TeachingPopoverTrigger disableButtonEnhancement><Button>How to prepare</Button></TeachingPopoverTrigger>
        <TeachingPopoverSurface aria-label="Review guide">
          <TeachingPopoverHeader icon={<span aria-hidden="true">i</span>} dismissButton={{'aria-label':'Dismiss review guide'}}>Before the meeting</TeachingPopoverHeader>
          <TeachingPopoverCarousel defaultValue="invite" onValueChange={(_,d)=>append(d.value)}
            onFinish={(_,d)=>append('!'+d.value)}>
            {['invite','notes'].map((value,index)=><TeachingPopoverCarouselCard key={value} value={value}>
              <TeachingPopoverBody>
                <TeachingPopoverTitle>{['Invite a reviewer','Share the agenda'][index]}</TeachingPopoverTitle>
                {['Choose a teammate on the review page.','Send the draft and note any open questions.'][index]}
              </TeachingPopoverBody>
            </TeachingPopoverCarouselCard>)}
            <TeachingPopoverCarouselFooter previous={{children:'Back',altText:'Skip'}} next={{children:'Next step',altText:'Done'}}>
              <TeachingPopoverCarouselNav aria-label="Preparation steps">
                {value=><TeachingPopoverCarouselNavButton aria-label={value==='invite'?'Invitation step':'Agenda step'}/>}
              </TeachingPopoverCarouselNav>
              <TeachingPopoverCarouselPageCount>{(n,total)=>n+' of '+total}</TeachingPopoverCarouselPageCount>
            </TeachingPopoverCarouselFooter>
          </TeachingPopoverCarousel>
        </TeachingPopoverSurface>
      </TeachingPopover>
      <Button>After</Button>
      <span id="log">History {history}.</span>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
