package app.concorde

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class LinksTest {

    @Test
    fun instagramShareLosesTheSharerId() {
        val s = Links.parse("https://www.instagram.com/p/DAbc123/?igsh=MWx1eGZ3c2s4")
        assertEquals("https://www.instagram.com/p/DAbc123/", s.url)
        assertEquals("instagram", s.platform)
        assertNull(s.text)
    }

    @Test
    fun xShareKeepsTheWordsAroundTheLink() {
        val s = Links.parse("Regardez ça https://x.com/someone/status/123?s=46&t=abcDEF.")
        assertEquals("https://x.com/someone/status/123", s.url)
        assertEquals("x", s.platform)
        assertEquals("Regardez ça .", s.text)
    }

    @Test
    fun utmAndFbclidGoOtherParamsStay() {
        assertEquals(
            "https://www.facebook.com/watch/?v=42",
            Links.clean("https://www.facebook.com/watch/?v=42&utm_source=share&fbclid=XYZ#frag"),
        )
    }

    @Test
    fun textWithoutLink() {
        val s = Links.parse("  Les bureaux de vote ferment à 18h  ")
        assertNull(s.url)
        assertNull(s.platform)
        assertEquals("Les bureaux de vote ferment à 18h", s.text)
    }

    @Test
    fun unknownHostHasNoPlatform() {
        assertNull(Links.platform("https://example.org/a"))
        assertEquals("tiktok", Links.platform("https://vm.tiktok.com/ZMabc/"))
    }

    @Test
    fun shortParametersStayOnAnOrdinarySite() {
        assertEquals("https://example.org/?s=vote&t=2", Links.clean("https://example.org/?s=vote&t=2"))
        assertEquals("https://example.org/?s=vote", Links.clean("https://example.org/?utm_medium=x&s=vote&UTM_Source=y"))
        assertEquals("https://x.com/i/status/1", Links.clean("https://x.com/i/status/1?s=20&t=abc&ref_src=z"))
        assertEquals("https://youtu.be/abc", Links.clean("https://youtu.be/abc?si=sharer"))
    }

    @Test
    fun linkInsideFrenchText() {
        val link = "https://www.instagram.com/p/DAbc123/"
        assertEquals(link, Links.parse("Regarde ça : « $link?igsh=abc » 😱 !").url)
        assertEquals(link, Links.parse("Incroyable ($link), non ?").url)
        assertEquals(link, Links.parse("Tu as vu $link\u00A0?").url)
        assertEquals(link, Links.parse("👉$link😱").url)
    }

    @Test
    fun aSecondLinkLosesTheSharerIdToo() {
        val s = Links.parse("https://x.com/a/status/1?s=46 et https://www.instagram.com/p/B/?igsh=SECRET")
        assertEquals("et https://www.instagram.com/p/B/", s.text)
    }

    @Test
    fun clipboard() {
        assertEquals(
            Links.Clip.Send("https://www.instagram.com/p/DAbc123/"),
            Links.fromClipboard("un message privé https://www.instagram.com/p/DAbc123/?igsh=abc à lire"),
        )
        assertEquals(Links.Clip.Confirm("hunter2"), Links.fromClipboard("hunter2"))
        assertEquals(Links.Clip.Nothing, Links.fromClipboard("  \n"))
        assertEquals(Links.Clip.Nothing, Links.fromClipboard(null))
    }

    @Test
    fun onlyWebLinksMayBeOpened() {
        assertTrue(Links.isWeb("https://example.org"))
        assertTrue(Links.isWeb("HTTP://example.org"))
        listOf("intent://x#Intent;end", "tel:123", "file:///a", "javascript:alert(1)", "").forEach { assertFalse(Links.isWeb(it)) }
    }

    @Test
    fun serverAddressIsCompleted() {
        assertEquals("http://192.168.1.5:8100", Links.serverAddress(" 192.168.1.5:8100/ "))
        assertEquals("http://192.168.1.5:8100", Links.serverAddress("http://192.168.1.5:8100/v1/health?x=1"))
        assertEquals("https://demo.example.org", Links.serverAddress("https://demo.example.org"))
        listOf("", "http://", "ftp://a.b", "not an address", "1.2.3.4:99999").forEach { assertNull(it, Links.serverAddress(it)) }
    }

    @Test
    fun sourceOfANote() {
        assertEquals("https://www.lemonde.fr/a", Links.source(" www.lemonde.fr/a "))
        assertEquals("https://example.org/a?id=1", Links.source("voir https://example.org/a?id=1&utm_source=x"))
        listOf("", "my neighbour", "word", "ftp://example.org", "javascript:alert(1)").forEach { assertNull(it, Links.source(it)) }
    }

    @Test
    fun everyFormOfAnInstagramLinkIsTheSamePost() {
        for (u in listOf("https://www.instagram.com/concorde_user/p/DgfCcpePsPU/?igsh=x", "https://www.instagram.com/p/DgfCcpePsPUtoy3SdHuMiQWjPxsDVbnk3FKYL00/", "https://www.instagram.com/p/DgfCcpePsPU"))
            assertEquals("https://www.instagram.com/p/DgfCcpePsPU/", Links.clean(u))
        assertEquals("https://www.instagram.com/reel/DgfWXD8vVfw/", Links.clean("https://www.instagram.com/some.one/reel/DgfWXD8vVfw/"))
        assertEquals("https://www.instagram.com/concorde_user/", Links.clean("https://www.instagram.com/concorde_user/"))
    }
}
