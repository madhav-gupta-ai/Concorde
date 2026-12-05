package app.concorde

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.Text
import androidx.compose.material3.Typography
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.RectangleShape
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.scale
import androidx.compose.ui.graphics.vector.PathParser
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextDecoration
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.em
import androidx.compose.ui.unit.sp

// The look of the website and the extension (backend/v1/static/site.css, extension/src/content.js): a pale
// paper ground, white cards with soft corners, warm greys for chips and quiet buttons, Ink for words and the
// main button, the phone's own sans throughout. Red: the logo, a bar that passed its mark. Mustard: the dot of
// an agreed note. No bright colour on a large surface.
val Paper = Color(0xFFF9F6EF)
val White = Color(0xFFFFFFFF)                // cards; not named Card, which is a card from the server (Api.kt)
val Tint = Color(0xFFEFEBE2)                 // chips, quiet buttons
val Soft = Color(0xFFEFEBE2)                 // a tip, a signal
val SoftInk = Color(0xFF8A5200)
val AgreeBg = Color(0xFFFFFFFF)
val AgreeInk = Color(0xFF0C0B14)
val Mustard = Color(0xFFDFA822)
val Ink = Color(0xFF0C0B14)
val Muted = Color(0xFF676570)
val RuleGrey = Color(0xFFE6E1D6)
val Field = Color(0xFFCFCABD)
val Low = Color(0xFF9B99A3)
val Red = Color(0xFFFF3B2F)
val ErrorRed = Color(0xFFA3231B)
val Pill = RoundedCornerShape(50)
val CardShape = RoundedCornerShape(14.dp)

/** A white card on the Paper ground, with a hairline so it holds on a bright screen. */
fun Modifier.card(): Modifier = background(White, CardShape).border(1.dp, RuleGrey, CardShape)

// The glow: the logo's red running into violet and blue. Always faint, and never behind long text.
private val Violet = Color(0xFF8B7CFF)
private val Blue = Color(0xFF4DA3FF)
val Glass = Paper.copy(alpha = 0.98f)        // the card over another app: a little of it shows through
fun glow(alpha: Float) = Brush.horizontalGradient(listOf(Red, Violet, Blue).map { it.copy(alpha = alpha) })
val Serif = FontFamily.Default               // the name is kept for the call sites; nothing is set in a serif any more

private val scheme = lightColorScheme(
    primary = Ink, onPrimary = Paper,
    secondary = Ink, onSecondary = Paper,
    background = Paper, onBackground = Ink,
    surface = Paper, onSurface = Ink,
    surfaceVariant = Tint, onSurfaceVariant = Muted,
    surfaceContainerLow = Paper, surfaceContainerHighest = Tint,
    outline = Low, outlineVariant = RuleGrey, error = ErrorRed,
)

// Material spaces letters out; the site does not.
private val type = Typography().run { copy(bodyLarge = bodyLarge.copy(letterSpacing = 0.sp), labelLarge = labelLarge.copy(letterSpacing = 0.sp)) }

@Composable
fun ConcordeTheme(content: @Composable () -> Unit) = MaterialTheme(colorScheme = scheme, typography = type, content = content)

/** Ink fill is the main action, warm grey is every other one. No outlines. */
@Composable
fun InkButton(text: String, modifier: Modifier = Modifier, primary: Boolean = false, enabled: Boolean = true, onClick: () -> Unit) =
    Button(
        onClick = onClick, enabled = enabled, shape = Pill, modifier = modifier.heightIn(min = 44.dp),
        contentPadding = PaddingValues(horizontal = 18.dp, vertical = 8.dp),
        colors = ButtonDefaults.buttonColors(
            containerColor = if (primary) Ink else Tint, contentColor = if (primary) Color.White else Ink,
            disabledContainerColor = Tint.copy(alpha = 0.5f), disabledContentColor = Muted,
        ),
    ) { Text(text, fontSize = 14.sp, fontWeight = FontWeight.SemiBold) }

@Composable
fun TextLink(text: String, modifier: Modifier = Modifier, onClick: () -> Unit) = Box(
    modifier.heightIn(min = 40.dp).clickable(role = Role.Button, onClick = onClick), contentAlignment = Alignment.CenterStart,
) { Text(text, fontSize = 14.sp, fontWeight = FontWeight.SemiBold, textDecoration = TextDecoration.Underline) }

@Composable
fun Title(text: String, size: Int = 20, modifier: Modifier = Modifier) =
    Text(text, modifier, fontFamily = Serif, fontWeight = FontWeight.Bold, fontSize = size.sp, lineHeight = (size * 1.2).sp, letterSpacing = (-0.01).em)

/** The sentence under a headline. */
@Composable
fun Lead(text: String, size: Int = 17) =
    Text(text, fontFamily = Serif, fontSize = size.sp, lineHeight = (size * 1.5).sp, color = Muted)

/** What a reader weighs: notes and posts. */
@Composable
fun Reading(text: String, color: Color = Ink) =
    Text(text, fontFamily = Serif, fontSize = 17.sp, lineHeight = 25.sp, color = color)

@Composable
fun Small(text: String, color: Color = Muted) = Text(text, fontSize = 13.sp, lineHeight = 19.sp, color = color)

@Composable
fun Kind(text: String) =
    Text(text.lowercase().replaceFirstChar(Char::uppercase), fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = Muted)

@Composable
fun Rule(color: Color = RuleGrey) = HorizontalDivider(thickness = 1.dp, color = color)

@Composable
fun Logo(width: Dp = 32.dp) =
    Image(painterResource(R.drawable.ic_concorde_symbol), contentDescription = null, modifier = Modifier.size(width))

@Composable
fun Tag(text: String) =
    Text(text, fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = Muted, modifier = Modifier.background(Tint, Pill).padding(horizontal = 10.dp, vertical = 3.dp))

/** A small round label. Filled (white, with a mustard dot) for a status that says something was agreed, strong (amber words) for one to notice. */
@Composable
fun Chip(text: String, filled: Boolean = false, strong: Boolean = false) = Row(
    Modifier.background(if (filled) AgreeBg else if (strong) Soft else Tint, Pill).padding(horizontal = 10.dp, vertical = 3.dp),
    verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp),
) {
    if (filled) Box(Modifier.size(8.dp).background(Mustard, Pill))
    Text(text, fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = if (filled) AgreeInk else if (strong) SoftInk else Muted)
}

/** A new part of a page: space, then its title. */
@Composable
fun PartTitle(text: String, lead: String? = null) = Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
    Title(text, 22, Modifier.padding(top = 12.dp))
    if (lead != null) Lead(lead, 16)
}

/** The site's icons: a 16-unit box, 1.75 stroke, square ends, current colour. */
object Icons {
    const val STORIES = "M2 3h12M2 6.5h12M2 10h7M2 13.5h7"
    const val RATE = "M2.5 2.5h11v11h-11zM5 8.2l2.2 2.2L11 6"
    const val SEARCH = "M7 2.5a4.5 4.5 0 1 0 0 9a4.5 4.5 0 0 0 0-9zM10.3 10.3l3.7 3.7"
    const val EVENTS = "M2.5 3.5h11v10h-11zM2.5 7h11M5.5 1.5v3.5M10.5 1.5v3.5"
    const val MORE = "M2 4h12M2 8h12M2 12h12"
    const val BELL = "M4 11.5V7.5a4 4 0 0 1 8 0v4l1 1.5H3l1-1.5zM6.5 14.5h3"
    const val GAME = "M2 2h12v12h-12zM6 6.4a2 2 0 1 1 2.8 1.9c-.6.3-.8.6-.8 1.2M8 10.8v1.4"
    const val CHECK = "M3 8.5l3.2 3.2L13 5"
}

@Composable
fun Icon(d: String, size: Dp = 20.dp, color: Color = Ink) {
    val path = remember(d) { PathParser().parsePathString(d).toPath() }
    Canvas(Modifier.size(size)) {
        scale(this.size.width / 16f, Offset.Zero) { drawPath(path, color, style = Stroke(1.6f, cap = StrokeCap.Round, join = StrokeJoin.Round)) }
    }
}

/** A block with a rule above it, as in the extension's panel. */
@Composable
fun Section(title: String?, content: @Composable ColumnScope.() -> Unit) = Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
    Rule()
    if (title != null) Box(Modifier.padding(top = 6.dp)) { Title(title, 18) }
    content()
}

@Composable
fun TintBox(content: @Composable ColumnScope.() -> Unit) =
    Column(Modifier.fillMaxWidth().background(Tint, CardShape).padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp), content = content)

@Composable
fun InkField(
    value: String, onChange: (String) -> Unit, hint: String, modifier: Modifier = Modifier,
    lines: Int = 1, keyboard: KeyboardType = KeyboardType.Text,
) = OutlinedTextField(
    value = value, onValueChange = onChange, modifier = modifier.fillMaxWidth(), shape = CardShape,
    minLines = lines, singleLine = lines == 1,
    textStyle = TextStyle(fontFamily = Serif, fontSize = 16.sp, color = Ink),
    placeholder = { Text(hint, color = Muted, fontFamily = Serif, fontSize = 16.sp) },
    keyboardOptions = KeyboardOptions(keyboardType = keyboard),
    colors = OutlinedTextFieldDefaults.colors(
        focusedContainerColor = White, unfocusedContainerColor = White,
        focusedBorderColor = Ink, unfocusedBorderColor = Field, cursorColor = Red,
    ),
)

/** The sources of a note: one row each, kind at the left, the action at the right. */
@Composable
fun Sources(sources: List<Source>, open: (String) -> Unit) {
    if (sources.isEmpty()) return
    Column {
        Rule()
        sources.forEach { s ->
            Row(
                Modifier.fillMaxWidth().heightIn(min = 44.dp).clickable { open(s.url) },
                verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                Box(Modifier.width(40.dp)) { Kind("Link") }
                Text(s.title.ifBlank { s.url }, Modifier.weight(1f), fontSize = 14.sp, maxLines = 2, overflow = TextOverflow.Ellipsis)
                Text("Open", fontSize = 14.sp, fontWeight = FontWeight.SemiBold, textDecoration = TextDecoration.Underline)
            }
            Rule()
        }
    }
}
