import { Routes, Route } from 'react-router-dom'
import Layout from './components/Layout'
import Login from './pages/Login'
import Search from './pages/Search'
import Home from './pages/Home'
import Category from './pages/Category'
import MyPage from './pages/MyPage'
import ExhibitionDetail from './pages/ExhibitionDetail'
import ExhibitionCreate from './pages/ExhibitionCreate'
import ArtworkAdd from './pages/ArtworkAdd'
import PublishSettings from './pages/PublishSettings'
import PublishDone from './pages/PublishDone'
import ProfilePage from './pages/ProfilePage'
import ProfileEdit from './pages/ProfileEdit'
import GuestbookList from './pages/GuestbookList'
import ExhibitionManage from './pages/ExhibitionManage'
import ArtworkManage from './pages/ArtworkManage'
import ArtworkFrame from './pages/ArtworkFrame'
import Decorate from './pages/Decorate'
import PlaceSearch from './pages/PlaceSearch'
import ComposeEdit from './pages/ComposeEdit'
import Preview from './pages/Preview'
import ImageViewer from './pages/ImageViewer'
import Enter from './pages/Enter'
import Upcoming from './pages/Upcoming'
import OpenReserve from './pages/OpenReserve'
import Splash from './pages/Splash'
import Signup from './pages/Signup'
import AIInput from './pages/AIInput'
import AIResult from './pages/AIResult'
import ExhibitionIntro from './pages/ExhibitionIntro'
import ShareRedirect from './pages/ShareRedirect'
import ExhibitionInfo from './pages/ExhibitionInfo'
import Neighbors from './pages/Neighbors'
import Alerts from './pages/Alerts'


function App() {
  return (
    <Routes>
      {/* 탭바 없는 화면 */}
      <Route path="/login" element={<Login />} />
      <Route path="/search" element={<Search />} />
      <Route path="/exhibitions/:id/enter" element={<Enter />} />
      <Route path="/exhibitions/:id/upcoming" element={<Upcoming />} />
      <Route path="/publish/reserve" element={<OpenReserve />} />
      <Route path="/splash" element={<Splash />} />
      <Route path="/signup" element={<Signup />} />
      <Route path="/ai" element={<AIInput />} />
      <Route path="/ai/result" element={<AIResult />} />
      <Route path="/exhibitions/:id/intro" element={<ExhibitionIntro />} />
      <Route path="/e/:slug" element={<ShareRedirect />} />
      <Route path="/exhibitions/:id/info" element={<ExhibitionInfo />} />
      <Route path="/neighbors" element={<Neighbors />} />
      <Route path="/exhibitions/:id/guestbook" element={<GuestbookList />} />
      <Route path="/profile/edit" element={<ProfileEdit />} />
      <Route path="/compose" element={<ComposeEdit />} />

      {/* 탭바 있는 화면 */}
      <Route element={<Layout />}>
        <Route path="/alerts" element={<Alerts />} />
        <Route path="/" element={<MyPage />} />
        <Route path="/home" element={<Home />} />
        <Route path="/categories" element={<Category />} />

        <Route path="/profile" element={<ProfilePage />} />
        <Route path="/profile/:userId" element={<ProfilePage />} />

        <Route path="/exhibitions/new" element={<ExhibitionCreate />} />
        <Route path="/exhibitions/:id/edit" element={<ExhibitionCreate />} />
        <Route path="/exhibitions/:id" element={<ExhibitionDetail />} />
        <Route path="/exhibitions/:id/manage" element={<ExhibitionManage />} />
        <Route path="/exhibitions/:id/artworks" element={<ArtworkManage />} />

        <Route path="/decorate" element={<Decorate />} />
        <Route path="/places" element={<PlaceSearch />} />
        <Route path="/artworks/new" element={<ArtworkAdd />} />
        <Route path="/artworks/:id/frame" element={<ArtworkFrame />} />
        <Route path="/artworks/:id/view" element={<ImageViewer />} />
        
        <Route path="/preview" element={<Preview />} />

        <Route path="/publish" element={<PublishSettings />} />
        <Route path="/publish/done" element={<PublishDone />} />
      </Route>
    </Routes>
  )
}

export default App
