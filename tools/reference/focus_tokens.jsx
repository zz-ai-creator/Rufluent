import React from 'react'
import {createRoot} from 'react-dom/client'
import {
  AppItem, AvatarGroup, AvatarGroupItem, AvatarGroupPopover, Card, ColorArea, ColorSlider,
  FluentProvider, InfoButton, List, ListItem, Nav, NavItem, Rating, Tag, TeachingPopoverCarousel,
  TeachingPopoverCarouselCard, TeachingPopoverCarouselNav, TeachingPopoverCarouselNavButton,
  TeachingPopoverHeader, Toast, ToastTitle, Toaster, Tree, TreeItem, TreeItemLayout,
  useToastController, webDarkTheme, webLightTheme,
} from '@fluentui/react-components'

function Sheet(){
  const {dispatchToast}=useToastController('toast')
  React.useEffect(()=>{
    dispatchToast(<Toast><ToastTitle>Saved</ToastTitle></Toast>,{timeout:-1,position:'bottom-end'})
  },[])
  return <>
    <Nav defaultSelectedValue="Files"><AppItem>Calendar</AppItem><NavItem value="Files">Files</NavItem></Nav>
    <ColorSlider aria-label="Hue"/>
    <ColorArea inputX={{'aria-label':'Saturation'}} inputY={{'aria-label':'Brightness'}}/>
    <AvatarGroup><AvatarGroupPopover count={2}><AvatarGroupItem name="Alex"/></AvatarGroupPopover></AvatarGroup>
    <Card aria-label="Card" defaultSelected={false}>Card</Card>
    <InfoButton aria-label="Help">Details</InfoButton>
    <List aria-label="Colors" navigationMode="items"><ListItem value="Amber">Amber</ListItem></List>
    <Rating aria-label="Stars" defaultValue={3}/>
    <TeachingPopoverCarousel defaultValue="A">
      <TeachingPopoverCarouselCard value="A">First</TeachingPopoverCarouselCard>
      <TeachingPopoverCarouselNav aria-label="Steps">
        {value=><TeachingPopoverCarouselNavButton aria-label={value}/>}
      </TeachingPopoverCarouselNav>
    </TeachingPopoverCarousel>
    <TeachingPopoverHeader dismissButton={{'aria-label':'Dismiss'}}>Guide</TeachingPopoverHeader>
    <Tree aria-label="Workspace"><TreeItem itemType="leaf" value="Design"><TreeItemLayout>Design</TreeItemLayout></TreeItem></Tree>
    <Tag dismissible>Remove</Tag>
    <Toaster toasterId="toast"/>
  </>
}
const root=createRoot(document.getElementById('app'))
root.render(<FluentProvider theme={{...(window.dark?webDarkTheme:webLightTheme),colorStrokeFocus2:'#cd136f'}}>
  <Sheet/>
</FluentProvider>)
