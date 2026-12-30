import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Button,TeachingPopover,TeachingPopoverTrigger,
  TeachingPopoverSurface,TeachingPopoverHeader,TeachingPopoverTitle,TeachingPopoverBody,
  TeachingPopoverCarousel,TeachingPopoverCarouselCard,TeachingPopoverCarouselFooter,
  TeachingPopoverCarouselNav,TeachingPopoverCarouselNavButton,TeachingPopoverCarouselPageCount} from '@fluentui/react-components'

function Page() {
  const [history,append]=React.useReducer((s,x)=>s+x,'')
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{display:'flex',padding:'240px 0 0',flexDirection:'column',gap:24,alignItems:'center'}}>
      <TeachingPopover appearance={window.brand?'brand':undefined}
        onOpenChange={(_,d)=>append(d.open?'+':'-')}>
        <TeachingPopoverTrigger disableButtonEnhancement><Button>Learn more</Button></TeachingPopoverTrigger>
        <TeachingPopoverSurface aria-label="Sharing tips">
          <TeachingPopoverHeader dismissButton={{'aria-label':'Dismiss'}}>Sharing</TeachingPopoverHeader>
          <TeachingPopoverCarousel defaultValue="A" onValueChange={(_,d)=>append(d.value)}
            onFinish={(_,d)=>append('!'+d.value)}>
            {['A','B','C'].map((value,index)=><TeachingPopoverCarouselCard key={value} value={value}>
              <TeachingPopoverBody>
                <TeachingPopoverTitle>{['Share a draft','Review suggestions','Publish changes'][index]}</TeachingPopoverTitle>
                {['Invite a reviewer before publishing.','Resolve comments with the author.','Send your update to the team.'][index]}
              </TeachingPopoverBody>
            </TeachingPopoverCarouselCard>)}
            <TeachingPopoverCarouselFooter previous={{children:'Back',altText:'Skip'}} next={{children:'Next',altText:'Done'}}>
              {window.counter?<TeachingPopoverCarouselPageCount>{(n,total)=>n+' of '+total}</TeachingPopoverCarouselPageCount>:
                <TeachingPopoverCarouselNav aria-label="Steps">
                  {value=><TeachingPopoverCarouselNavButton aria-label={'Step '+value}/>}
                </TeachingPopoverCarouselNav>}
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
