package com.eli.transcriber

import android.app.NotificationManager
import android.content.Intent
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.selection.SelectionContainer
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.rounded.ArrowBack
import androidx.compose.material.icons.rounded.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.input.nestedscroll.nestedScroll
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextDirection
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

class MainActivity : ComponentActivity() {
    private val route = mutableStateOf("home")

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        savedInstanceState?.getString("route")?.let { route.value = it }
        handle(intent)
        UpdateWorker.schedule(this)
        Thread { Catalog.refresh(applicationContext) }.start()
        setContent { AppTheme { App(route) } }
    }

    override fun onSaveInstanceState(out: Bundle) { super.onSaveInstanceState(out); out.putString("route", route.value) }

    override fun onNewIntent(intent: Intent) { super.onNewIntent(intent); handle(intent) }

    /** Opened from a result notification: show that transcript and dismiss the notification (it has been read). */
    private fun handle(i: Intent) {
        if (BuildConfig.DEBUG && i.hasExtra("seed")) Thread { Bench.run(applicationContext, i.getIntExtra("seed", 0)) }.start()
        val id = i.getLongExtra("id", 0)
        if (id == 0L) return
        getSystemService(NotificationManager::class.java).cancel(TranscribeService.notifId(id))
        route.value = "detail:$id"
        if (i.getBooleanExtra("share", false)) Thread { Store.get(this, id)?.let { runOnUiThread { shareText(this, it.text) } } }.start()
        i.removeExtra("id")
    }
}

@Composable
fun App(route: MutableState<String>) {
    val r = route.value
    BackHandler(enabled = r != "home") { route.value = "home" }
    AnimatedContent(r, transitionSpec = { fadeIn() togetherWith fadeOut() }, label = "nav") { cur ->
        when {
            cur.startsWith("detail:") -> DetailScreen(cur.removePrefix("detail:").toLong()) { route.value = "home" }
            cur == "langs" -> LanguagesScreen { route.value = "home" }
            else -> HomeScreen(onOpen = { route.value = "detail:$it" }, onLangs = { route.value = "langs" })
        }
    }
}

// ---------- home ----------

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun HomeScreen(onOpen: (Long) -> Unit, onLangs: () -> Unit) {
    val ctx = LocalContext.current
    val ver by AppState.storeVersion.collectAsState()
    val job by AppState.job.collectAsState()
    var q by rememberSaveable { mutableStateOf("") }
    var rows by remember { mutableStateOf<List<Row>?>(null) }
    LaunchedEffect(q, ver) {
        if (q.isNotEmpty()) kotlinx.coroutines.delay(150)  // let typing settle
        rows = kotlinx.coroutines.withContext(kotlinx.coroutines.Dispatchers.IO) { Store.list(ctx, q.trim()) }
    }
    val items = rows.orEmpty()
    val scroll = TopAppBarDefaults.exitUntilCollapsedScrollBehavior()

    Scaffold(
        modifier = Modifier.nestedScroll(scroll.nestedScrollConnection),
        topBar = {
            LargeTopAppBar(
                title = { Text(stringResource(R.string.home_title), fontWeight = FontWeight.Bold) },
                actions = {
                    IconButton(onClick = onLangs) { Icon(Icons.Rounded.Translate, stringResource(R.string.languages)) }
                },
                scrollBehavior = scroll,
            )
        },
    ) { pad ->
        LazyColumn(
            contentPadding = PaddingValues(start = 16.dp, end = 16.dp, top = pad.calculateTopPadding(), bottom = pad.calculateBottomPadding() + 24.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            job?.let { item(key = "job") { JobCard(it) } }
            if (rows == null) {
                // first load
            } else if (items.isEmpty() && q.isBlank()) {
                if (job == null) item(key = "empty") { EmptyState() }
            } else {
                item(key = "search") {
                    OutlinedTextField(
                        value = q, onValueChange = { q = it }, singleLine = true,
                        placeholder = { Text(stringResource(R.string.search_hint)) },
                        leadingIcon = { Icon(Icons.Rounded.Search, null) },
                        trailingIcon = { if (q.isNotEmpty()) IconButton(onClick = { q = "" }) { Icon(Icons.Rounded.Close, stringResource(R.string.clear)) } },
                        shape = RoundedCornerShape(28.dp),
                        colors = OutlinedTextFieldDefaults.colors(
                            unfocusedContainerColor = MaterialTheme.colorScheme.surfaceContainerLow,
                            focusedContainerColor = MaterialTheme.colorScheme.surfaceContainerLow,
                            unfocusedBorderColor = Color.Transparent,
                        ),
                        modifier = Modifier.fillMaxWidth(),
                    )
                }
                items(items, key = { it.id }) { e -> EntryCard(e, q.trim()) { onOpen(e.id) } }
                if (items.isEmpty()) item { Text(stringResource(R.string.no_results), color = MaterialTheme.colorScheme.onSurfaceVariant, modifier = Modifier.padding(16.dp)) }
            }
        }
    }
}

@Composable
fun Pill(text: String, icon: ImageVector? = null, container: Color = MaterialTheme.colorScheme.primaryContainer,
         content: Color = MaterialTheme.colorScheme.onPrimaryContainer) {
    Surface(shape = CircleShape, color = container, contentColor = content) {
        Row(Modifier.padding(horizontal = 10.dp, vertical = 4.dp), verticalAlignment = Alignment.CenterVertically) {
            if (icon != null) { Icon(icon, null, Modifier.size(14.dp)); Spacer(Modifier.width(4.dp)) }
            Text(text, style = MaterialTheme.typography.labelMedium)
        }
    }
}

@Composable
fun EntryCard(e: Row, q: String, onClick: () -> Unit) {
    Card(
        onClick = onClick,
        shape = RoundedCornerShape(24.dp),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceContainerLow),
        modifier = Modifier.fillMaxWidth(),
    ) {
        Column(Modifier.padding(horizontal = 18.dp, vertical = 16.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Pill(Languages.name(LocalContext.current, e.lang))
                Spacer(Modifier.width(8.dp))
                Pill(fmtDuration(e.seconds), Icons.Rounded.GraphicEq,
                    MaterialTheme.colorScheme.surfaceContainerHigh, MaterialTheme.colorScheme.onSurfaceVariant)
                Spacer(Modifier.weight(1f))
                Text(fmtWhen(LocalContext.current, e.id), style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            Spacer(Modifier.height(10.dp))
            Text(highlight(e.preview.replace('\n', ' '), q), style = MaterialTheme.typography.bodyLarge.copy(lineHeight = 24.sp, textDirection = TextDirection.Content),
                maxLines = 3, overflow = TextOverflow.Ellipsis)
        }
    }
}

@Composable
private fun highlight(text: String, q: String) = buildAnnotatedString {
    if (q.isBlank()) { append(text); return@buildAnnotatedString }
    val t = text
    var start = 0
    while (true) {
        val k = t.indexOf(q, start, ignoreCase = true)
        if (k < 0) { append(t.substring(start)); break }
        append(t.substring(start, k))
        withStyle(SpanStyle(background = MaterialTheme.colorScheme.secondaryContainer, fontWeight = FontWeight.SemiBold)) { append(t.substring(k, k + q.length)) }
        start = k + q.length
    }
}

@Composable
fun JobCard(s: JobStatus) {
    Card(
        shape = RoundedCornerShape(24.dp),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.primaryContainer),
        modifier = Modifier.fillMaxWidth(),
    ) {
        Column(Modifier.padding(18.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                CircularProgressIndicator(Modifier.size(20.dp), strokeWidth = 2.5.dp)
                Spacer(Modifier.width(12.dp))
                Text(s.title, style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.SemiBold)
            }
            if (!s.detail.isNullOrBlank()) {
                Spacer(Modifier.height(8.dp))
                Text(s.detail, style = MaterialTheme.typography.bodyMedium, maxLines = 3, overflow = TextOverflow.Ellipsis)
            }
            Spacer(Modifier.height(12.dp))
            if (s.progress >= 0) LinearProgressIndicator(progress = { s.progress }, Modifier.fillMaxWidth().clip(CircleShape))
            else LinearProgressIndicator(Modifier.fillMaxWidth().clip(CircleShape))
        }
    }
}

@Composable
fun EmptyState() {
    Column(Modifier.fillMaxWidth().padding(top = 24.dp), horizontalAlignment = Alignment.CenterHorizontally) {
        Image(painterResource(R.drawable.ic_logo), null, Modifier.size(104.dp))
        Spacer(Modifier.height(20.dp))
        Text(stringResource(R.string.empty_title), style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold, textAlign = TextAlign.Center)
        Spacer(Modifier.height(6.dp))
        Text(stringResource(R.string.empty_sub),
            style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant, textAlign = TextAlign.Center,
            modifier = Modifier.padding(horizontal = 24.dp))
        Spacer(Modifier.height(24.dp))
        Step(1, Icons.Rounded.Mic, stringResource(R.string.step1_title), stringResource(R.string.step1_sub))
        Step(2, Icons.Rounded.Share, stringResource(R.string.step2_title), stringResource(R.string.step2_sub))
        Step(3, Icons.Rounded.Notifications, stringResource(R.string.step3_title), stringResource(R.string.step3_sub))
    }
}

@Composable
private fun Step(n: Int, icon: ImageVector, title: String, sub: String) {
    Row(Modifier.fillMaxWidth().padding(vertical = 6.dp).clip(RoundedCornerShape(20.dp))
        .background(MaterialTheme.colorScheme.surfaceContainerLow).padding(14.dp), verticalAlignment = Alignment.CenterVertically) {
        Box(Modifier.size(40.dp).clip(CircleShape).background(Brush.linearGradient(listOf(BrandA, BrandB))), contentAlignment = Alignment.Center) {
            Icon(icon, null, tint = Color.White, modifier = Modifier.size(20.dp))
        }
        Spacer(Modifier.width(14.dp))
        Column(Modifier.weight(1f)) {
            Text(title, style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.SemiBold)
            Text(sub, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        Text("$n", style = MaterialTheme.typography.titleLarge, color = MaterialTheme.colorScheme.outlineVariant, fontWeight = FontWeight.Bold)
    }
}

// ---------- detail ----------

@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
@Composable
fun DetailScreen(id: Long, onBack: () -> Unit) {
    val ctx = LocalContext.current
    val e = remember(id) { Store.get(ctx, id) }
    if (e == null) { LaunchedEffect(Unit) { onBack() }; return }
    var confirm by remember { mutableStateOf(false) }
    var times by rememberSaveable { mutableStateOf(false) }
    var menu by remember { mutableStateOf(false) }

    Scaffold(
        topBar = {
            TopAppBar(
                navigationIcon = { IconButton(onClick = onBack) { Icon(Icons.AutoMirrored.Rounded.ArrowBack, stringResource(R.string.back)) } },
                title = { Text(e.name, maxLines = 1, overflow = TextOverflow.Ellipsis, style = MaterialTheme.typography.titleMedium) },
                actions = {
                    if (e.cues.isNotEmpty()) IconToggleButton(checked = times, onCheckedChange = { times = it }) {
                        Icon(Icons.Rounded.Subtitles, stringResource(R.string.timestamps))
                    }
                    IconButton(onClick = { confirm = true }) { Icon(Icons.Rounded.DeleteOutline, stringResource(R.string.delete)) }
                },
            )
        },
        bottomBar = {
            Surface(color = MaterialTheme.colorScheme.surfaceContainer) {
                Row(Modifier.fillMaxWidth().navigationBarsPadding().padding(horizontal = 16.dp, vertical = 12.dp),
                    horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    FilledTonalButton(onClick = { copyText(ctx, e.text) }, Modifier.weight(1f).height(52.dp)) {
                        Icon(Icons.Rounded.ContentCopy, null, Modifier.size(18.dp)); Spacer(Modifier.width(8.dp)); Text(stringResource(R.string.copy))
                    }
                    Box(Modifier.weight(1f)) {
                        Button(onClick = { if (e.cues.isEmpty()) shareText(ctx, e.text) else menu = true }, Modifier.fillMaxWidth().height(52.dp)) {
                            Icon(Icons.Rounded.Share, null, Modifier.size(18.dp)); Spacer(Modifier.width(8.dp)); Text(stringResource(R.string.share))
                        }
                        DropdownMenu(expanded = menu, onDismissRequest = { menu = false }) {
                            DropdownMenuItem(text = { Text(stringResource(R.string.share_as_text)) }, leadingIcon = { Icon(Icons.Rounded.Notes, null) },
                                onClick = { menu = false; shareText(ctx, e.text) })
                            DropdownMenuItem(text = { Text(stringResource(R.string.share_as_srt)) }, leadingIcon = { Icon(Icons.Rounded.Subtitles, null) },
                                onClick = { menu = false; shareFile(ctx, e.name, "srt", "application/x-subrip", Subtitles.srt(e.cues)) })
                            DropdownMenuItem(text = { Text(stringResource(R.string.share_as_vtt)) }, leadingIcon = { Icon(Icons.Rounded.Subtitles, null) },
                                onClick = { menu = false; shareFile(ctx, e.name, "vtt", "text/vtt", Subtitles.vtt(e.cues)) })
                        }
                    }
                }
            }
        },
    ) { pad ->
        Column(Modifier.padding(pad).verticalScroll(rememberScrollState()).padding(horizontal = 20.dp, vertical = 8.dp)) {
            FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Pill(Languages.name(ctx, e.lang), Icons.Rounded.Translate)
                Pill(fmtDuration(e.seconds), Icons.Rounded.GraphicEq,
                    MaterialTheme.colorScheme.secondaryContainer, MaterialTheme.colorScheme.onSecondaryContainer)
                Pill(fmtWhen(ctx, e.id), Icons.Rounded.Schedule,
                    MaterialTheme.colorScheme.surfaceContainerHigh, MaterialTheme.colorScheme.onSurfaceVariant)
            }
            Spacer(Modifier.height(16.dp))
            Surface(shape = RoundedCornerShape(24.dp), color = MaterialTheme.colorScheme.surfaceContainerLow, modifier = Modifier.fillMaxWidth()) {
                SelectionContainer {
                    if (times) Column(Modifier.padding(vertical = 12.dp)) {
                        for (c in e.cues) Row(Modifier.padding(horizontal = 20.dp, vertical = 6.dp)) {
                            Text(Subtitles.clock(c.start), style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary,
                                modifier = Modifier.width(64.dp).padding(top = 3.dp))
                            Text(c.text.replace('\n', ' '), style = MaterialTheme.typography.bodyLarge.copy(textDirection = TextDirection.Content))
                        }
                    } else Text(e.text, Modifier.padding(20.dp), style = MaterialTheme.typography.bodyLarge.copy(fontSize = 19.sp, lineHeight = 31.sp, textDirection = TextDirection.Content))
                }
            }
            Spacer(Modifier.height(16.dp))
        }
    }

    if (confirm) AlertDialog(
        onDismissRequest = { confirm = false },
        icon = { Icon(Icons.Rounded.DeleteOutline, null) },
        title = { Text(stringResource(R.string.delete_question)) },
        confirmButton = { TextButton(onClick = { Store.delete(ctx, id); confirm = false; onBack() }) { Text(stringResource(R.string.delete)) } },
        dismissButton = { TextButton(onClick = { confirm = false }) { Text(stringResource(R.string.cancel)) } },
    )
}

// ---------- languages ----------

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun LanguagesScreen(onBack: () -> Unit) {
    val ctx = LocalContext.current
    val downloads by AppState.downloads.collectAsState()
    val catVer by AppState.catalogVersion.collectAsState()
    val modelsVer by AppState.modelsVersion.collectAsState()
    var tick by remember { mutableIntStateOf(0) }
    // a fresh look at the project's list each time the screen opens (at most hourly)
    LaunchedEffect(Unit) { kotlinx.coroutines.withContext(kotlinx.coroutines.Dispatchers.IO) { Catalog.refresh(ctx, maxAgeMs = 3600_000L) } }
    val models = remember(catVer, modelsVer, downloads.keys, tick) {
        Catalog.models(ctx).sortedWith(compareByDescending<AsrModel> { ModelStore.isInstalled(ctx, it) }.thenBy { Languages.modelName(ctx, it) })
    }

    Scaffold(
        topBar = {
            TopAppBar(
                navigationIcon = { IconButton(onClick = onBack) { Icon(Icons.AutoMirrored.Rounded.ArrowBack, stringResource(R.string.back)) } },
                title = { Text(stringResource(R.string.languages), fontWeight = FontWeight.Bold) },
            )
        },
    ) { pad ->
        LazyColumn(contentPadding = PaddingValues(start = 16.dp, end = 16.dp, top = pad.calculateTopPadding(), bottom = pad.calculateBottomPadding() + 24.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp)) {
            item {
                Surface(shape = RoundedCornerShape(24.dp), color = MaterialTheme.colorScheme.primaryContainer, modifier = Modifier.fillMaxWidth().padding(bottom = 8.dp)) {
                    Row(Modifier.padding(18.dp), verticalAlignment = Alignment.CenterVertically) {
                        Icon(Icons.Rounded.AutoAwesome, null)
                        Spacer(Modifier.width(14.dp))
                        Text(stringResource(R.string.langs_info), style = MaterialTheme.typography.bodyMedium)
                    }
                }
            }
            items(models, key = { it.file }) { m ->
                val p = downloads[m.file]
                val installed = ModelStore.isInstalled(ctx, m)
                val update = ModelStore.hasUpdate(ctx, m)
                val incompatible = ModelStore.isIncompatible(ctx, m.file, m.sha)
                ListItem(
                    modifier = Modifier.clip(RoundedCornerShape(20.dp)),
                    colors = ListItemDefaults.colors(containerColor = MaterialTheme.colorScheme.surfaceContainerLow),
                    headlineContent = { Text(Languages.modelName(ctx, m), fontWeight = FontWeight.Medium) },
                    supportingContent = {
                        Text(when {
                            p != null -> stringResource(R.string.downloading_pct, (p * 100).toInt())
                            incompatible -> stringResource(R.string.needs_app_update)
                            update -> stringResource(R.string.update_available)
                            installed -> stringResource(R.string.installed_size, stringResource(R.string.size_mb, m.mb))
                            else -> stringResource(R.string.size_mb, m.mb)
                        })
                    },
                    leadingContent = {
                        Box(Modifier.size(40.dp).clip(CircleShape).background(
                            if (installed) Brush.linearGradient(listOf(BrandA, BrandB))
                            else Brush.linearGradient(listOf(MaterialTheme.colorScheme.surfaceContainerHigh, MaterialTheme.colorScheme.surfaceContainerHigh))),
                            contentAlignment = Alignment.Center) {
                            Text(m.langs.first { it != "en" || m.langs.size == 1 }.uppercase(), style = MaterialTheme.typography.labelLarge,
                                color = if (installed) Color.White else MaterialTheme.colorScheme.onSurfaceVariant, fontWeight = FontWeight.Bold)
                        }
                    },
                    trailingContent = {
                        when {
                            p != null -> CircularProgressIndicator(progress = { p }, Modifier.size(28.dp), strokeWidth = 3.dp)
                            incompatible -> Icon(Icons.Rounded.ErrorOutline, null, tint = MaterialTheme.colorScheme.onSurfaceVariant)
                            update -> FilledTonalIconButton(onClick = { TranscribeService.download(ctx, m.file) }) { Icon(Icons.Rounded.Update, stringResource(R.string.update_available)) }
                            installed -> IconButton(onClick = { ModelStore.delete(ctx, m); tick++ }) { Icon(Icons.Rounded.DeleteOutline, stringResource(R.string.delete)) }
                            else -> FilledTonalIconButton(onClick = { TranscribeService.download(ctx, m.file) }) { Icon(Icons.Rounded.Download, stringResource(R.string.download)) }
                        }
                    },
                )
            }
        }
    }
}
