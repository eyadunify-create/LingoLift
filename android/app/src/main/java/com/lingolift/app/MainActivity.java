package com.lingolift.app;

import android.app.Activity;
import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.media.MediaPlayer;
import android.os.Bundle;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.ArrayAdapter;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.Spinner;
import android.widget.TextView;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.util.ArrayList;
import java.util.Locale;
import java.util.Random;

public class MainActivity extends Activity {

    private static final String PREFS = "lingolift";
    private FrameLayout container;
    private TextToSpeech tts;
    private boolean ttsReady = false;
    private Locale currentLocale = Locale.ENGLISH;

    private JSONObject root;
    private JSONArray languages;
    private final ArrayList<String> langNames = new ArrayList<>();
    private final ArrayList<String> langCodes = new ArrayList<>();

    private int langIndex = 0;
    private int levelIndex = 0;
    private int lessonIndex = -1;
    private final String[] levels = {"A1", "A2", "B1", "B2"};

    private SharedPreferences prefs;
    private int xp = 0;
    private int streak = 1;

    private LinearLayout homeView;
    private ScrollView lessonScroll;
    private LinearLayout lessonView;
    private ScrollView quizScroll;
    private LinearLayout quizView;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        prefs = getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        xp = prefs.getInt("xp", 0);
        streak = prefs.getInt("streak", 1);

        container = new FrameLayout(this);
        setContentView(container);

        loadContent();
        initTts();

        buildHome();
        showHome();
    }

    private void loadContent() {
        try {
            BufferedReader br = new BufferedReader(new InputStreamReader(getAssets().open("content.json"), "UTF-8"));
            StringBuilder sb = new StringBuilder();
            String line;
            while ((line = br.readLine()) != null) sb.append(line);
            br.close();
            root = new JSONObject(sb.toString());
            languages = root.getJSONArray("languages");
            for (int i = 0; i < languages.length(); i++) {
                JSONObject l = languages.getJSONObject(i);
                langNames.add(l.getString("name"));
                langCodes.add(l.getString("code"));
            }
        } catch (Exception e) {
            TextView t = new TextView(this);
            t.setText("Failed to load content: " + e.getMessage());
            container.addView(t);
        }
    }

    private void initTts() {
        tts = new TextToSpeech(this, status -> {
            if (status == TextToSpeech.SUCCESS) {
                ttsReady = true;
                updateTtsLanguage();
            }
        });
    }

    private void updateTtsLanguage() {
        if (!ttsReady) return;
        try {
            String code = langCodes.get(langIndex);
            Locale loc = new Locale(code);
            int res = tts.setLanguage(loc);
            if (res == TextToSpeech.LANG_MISSING_DATA || res == TextToSpeech.LANG_NOT_SUPPORTED) {
                tts.setLanguage(Locale.ENGLISH);
            } else {
                currentLocale = loc;
            }
        } catch (Exception ignored) {
        }
    }

    private void speak(String text) {
        if (!ttsReady) return;
        tts.speak(text, TextToSpeech.QUEUE_FLUSH, null, "utt");
    }

    // ---------- HOME ----------

    private void buildHome() {
        homeView = new LinearLayout(this);
        homeView.setOrientation(LinearLayout.VERTICAL);
        homeView.setBackgroundColor(color("bg"));

        // top bar
        LinearLayout top = new LinearLayout(this);
        top.setOrientation(LinearLayout.HORIZONTAL);
        top.setGravity(Gravity.CENTER_VERTICAL);
        top.setPadding(dp(16), dp(12), dp(16), dp(12));
        top.setBackground(rounded(color("primary"), 0));
        TextView title = new TextView(this);
        title.setText("LingoLift");
        title.setTextColor(Color.WHITE);
        title.setTextSize(22);
        title.setTypeface(null, Typeface.BOLD);
        top.addView(title, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1));
        TextView stats = new TextView(this);
        stats.setText("XP " + xp + "   Streak " + streak);
        stats.setTextColor(Color.WHITE);
        stats.setTextSize(14);
        top.addView(stats);
        homeView.addView(top, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        // language + level row
        LinearLayout row = new LinearLayout(this);
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.setPadding(dp(12), dp(12), dp(12), dp(4));
        Spinner spinner = new Spinner(this);
        ArrayAdapter<String> adapter = new ArrayAdapter<>(this, android.R.layout.simple_spinner_item, langNames);
        adapter.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
        spinner.setAdapter(adapter);
        spinner.setSelection(langIndex);
        spinner.setOnItemSelectedListener(new android.widget.AdapterView.OnItemSelectedListener() {
            public void onItemSelected(android.widget.AdapterView<?> p, View v, int pos, long id) {
                langIndex = pos;
                updateTtsLanguage();
                refreshLessonList(listContainer);
            }
            public void onNothingSelected(android.widget.AdapterView<?> p) {
            }
        });
        row.addView(spinner, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1));

        // level buttons
        LinearLayout levelsRow = new LinearLayout(this);
        levelsRow.setOrientation(LinearLayout.HORIZONTAL);
        levelsRow.setPadding(dp(12), dp(4), dp(12), dp(8));
        for (int i = 0; i < levels.length; i++) {
            final int idx = i;
            Button b = new Button(this);
            b.setText(levels[i]);
            b.setTextSize(13);
            b.setAllCaps(false);
            b.setBackground(rounded(i == levelIndex ? color("primary") : color("card"), dp(20)));
            b.setTextColor(i == levelIndex ? Color.WHITE : color("text"));
            b.setOnClickListener(v -> {
                levelIndex = idx;
                buildHome();
                showHome();
            });
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1);
            lp.setMargins(dp(4), 0, dp(4), 0);
            levelsRow.addView(b, lp);
        }
        homeView.addView(row);
        homeView.addView(levelsRow);

        Button quizBtn = new Button(this);
        quizBtn.setText("Start level quiz");
        quizBtn.setAllCaps(false);
        quizBtn.setBackground(rounded(color("blue"), dp(12)));
        quizBtn.setTextColor(Color.WHITE);
        quizBtn.setOnClickListener(v -> openQuiz());
        LinearLayout.LayoutParams qbp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        qbp.setMargins(dp(12), dp(4), dp(12), dp(8));
        homeView.addView(quizBtn, qbp);

        // lesson list container
        listContainer = new LinearLayout(this);
        listContainer.setOrientation(LinearLayout.VERTICAL);
        listContainer.setPadding(dp(12), dp(4), dp(12), dp(12));
        ScrollView sv = new ScrollView(this);
        sv.addView(listContainer);
        homeView.addView(sv, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1));

        refreshLessonList(listContainer);
    }

    private LinearLayout listContainer;

    private void refreshLessonList(LinearLayout container) {
        container.removeAllViews();
        try {
            JSONObject lang = languages.getJSONObject(langIndex);
            JSONObject level = lang.getJSONObject("levels").getJSONObject(levels[levelIndex]);
            JSONArray lessons = level.getJSONArray("lessons");
            for (int i = 0; i < lessons.length(); i++) {
                final int idx = i;
                JSONObject ls = lessons.getJSONObject(i);
                LinearLayout card = new LinearLayout(this);
                card.setOrientation(LinearLayout.VERTICAL);
                card.setPadding(dp(14), dp(12), dp(14), dp(12));
                card.setBackground(rounded(color("card"), dp(16)));
                // accent border via layered drawable not needed
                TextView t = new TextView(this);
                t.setText(ls.getString("title"));
                t.setTextSize(16);
                t.setTypeface(null, Typeface.BOLD);
                t.setTextColor(color("text"));
                card.addView(t);
                TextView g = new TextView(this);
                g.setText(ls.optString("goal", ""));
                g.setTextSize(13);
                g.setTextColor(color("muted"));
                card.addView(g);

                String key = langCodes.get(langIndex) + "|" + levels[levelIndex] + "|" + idx;
                boolean done = prefs.getBoolean(key, false);
                if (done) {
                    TextView chip = new TextView(this);
                    chip.setText("Done");
                    chip.setTextSize(12);
                    chip.setTextColor(Color.WHITE);
                    chip.setPadding(dp(8), dp(2), dp(8), dp(2));
                    chip.setBackground(rounded(color("primary"), dp(10)));
                    card.addView(chip);
                }

                card.setOnClickListener(v -> openLesson(idx));
                LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
                lp.setMargins(0, 0, 0, dp(10));
                container.addView(card, lp);
            }
        } catch (Exception e) {
            TextView t = new TextView(this);
            t.setText("Error: " + e.getMessage());
            container.addView(t);
        }
    }

    // ---------- LESSON ----------

    private void openLesson(int index) {
        buildLesson(index);
        showLesson();
    }

    private void buildLesson(int index) {
        lessonIndex = index;
        lessonScroll = new ScrollView(this);
        lessonView = new LinearLayout(this);
        lessonView.setOrientation(LinearLayout.VERTICAL);
        lessonView.setPadding(dp(12), dp(12), dp(12), dp(24));
        lessonView.setBackgroundColor(color("bg"));
        lessonScroll.addView(lessonView);

        // back
        Button back = new Button(this);
        back.setText("< Back");
        back.setAllCaps(false);
        back.setOnClickListener(v -> showHome());
        lessonView.addView(back);

        try {
            JSONObject lang = languages.getJSONObject(langIndex);
            JSONObject level = lang.getJSONObject("levels").getJSONObject(levels[levelIndex]);
            JSONArray lessons = level.getJSONArray("lessons");
            JSONObject ls = lessons.getJSONObject(lessonIndex);

            TextView title = new TextView(this);
            title.setText(ls.getString("title"));
            title.setTextSize(20);
            title.setTypeface(null, Typeface.BOLD);
            title.setTextColor(color("text"));
            title.setPadding(0, dp(8), 0, dp(8));
            lessonView.addView(title);

            // goal card
            addCard(lessonView, "Goal", ls.optString("goal", ""), color("blue"));

            // dialogue
            JSONArray dialog = ls.optJSONArray("dialog");
            if (dialog != null && dialog.length() > 0) {
                TextView dh = new TextView(this);
                dh.setText("Dialogue");
                dh.setTextSize(16);
                dh.setTypeface(null, Typeface.BOLD);
                dh.setPadding(0, dp(8), 0, dp(4));
                lessonView.addView(dh);
                for (int i = 0; i < dialog.length(); i++) {
                    JSONObject d = dialog.getJSONObject(i);
                    LinearLayout bubble = new LinearLayout(this);
                    bubble.setOrientation(LinearLayout.VERTICAL);
                    bubble.setPadding(dp(12), dp(8), dp(12), dp(8));
                    bubble.setBackground(rounded(color("card"), dp(12)));
                    TextView s = new TextView(this);
                    s.setText(d.optString("s", "") + ":");
                    s.setTextSize(12);
                    s.setTextColor(color("muted"));
                    bubble.addView(s);
                    TextView t = new TextView(this);
                    t.setText(d.optString("t", ""));
                    t.setTextSize(16);
                    t.setTextColor(color("text"));
                    bubble.addView(t);
                    if (d.has("ro")) {
                        TextView r = new TextView(this);
                        r.setText(d.optString("ro", ""));
                        r.setTextSize(13);
                        r.setTextColor(color("muted"));
                        bubble.addView(r);
                    }
                    TextView en = new TextView(this);
                    en.setText(d.optString("en", ""));
                    en.setTextSize(13);
                    en.setTextColor(color("muted"));
                    bubble.addView(en);
                    Button listen = new Button(this);
                    listen.setText("Listen");
                    listen.setAllCaps(false);
                    final String txt = d.optString("t", "");
                    listen.setOnClickListener(v -> speak(txt));
                    bubble.addView(listen);
                    LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
                    lp.setMargins(0, 0, 0, dp(6));
                    lessonView.addView(bubble, lp);
                }
            }

            // phrases
            TextView ph = new TextView(this);
            ph.setText("Phrases");
            ph.setTextSize(16);
            ph.setTypeface(null, Typeface.BOLD);
            ph.setPadding(0, dp(8), 0, dp(4));
            lessonView.addView(ph);
            JSONArray items = ls.getJSONArray("items");
            for (int i = 0; i < items.length(); i++) {
                JSONObject it = items.getJSONObject(i);
                LinearLayout card = new LinearLayout(this);
                card.setOrientation(LinearLayout.VERTICAL);
                card.setPadding(dp(12), dp(10), dp(12), dp(10));
                card.setBackground(rounded(color("card"), dp(12)));
                TextView t = new TextView(this);
                t.setText(it.optString("t", ""));
                t.setTextSize(17);
                t.setTextColor(color("text"));
                card.addView(t);
                if (it.has("ro")) {
                    TextView r = new TextView(this);
                    r.setText(it.optString("ro", ""));
                    r.setTextSize(13);
                    r.setTextColor(color("muted"));
                    card.addView(r);
                }
                TextView en = new TextView(this);
                en.setText(it.optString("en", ""));
                en.setTextSize(13);
                en.setTextColor(color("muted"));
                card.addView(en);
                LinearLayout actions = new LinearLayout(this);
                actions.setOrientation(LinearLayout.HORIZONTAL);
                Button listen = new Button(this);
                listen.setText("Listen");
                listen.setAllCaps(false);
                final String txt = it.optString("t", "");
                listen.setOnClickListener(v -> speak(txt));
                actions.addView(listen);
                Button slow = new Button(this);
                slow.setText("Slow");
                slow.setAllCaps(false);
                slow.setOnClickListener(v -> speak(txt));
                actions.addView(slow);
                card.addView(actions);
                LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
                lp.setMargins(0, 0, 0, dp(8));
                lessonView.addView(card, lp);
            }

            // grammar
            addCard(lessonView, ls.optString("grammar_title", "Grammar"), ls.optString("grammar", ""), color("purple"));
            JSONArray examples = ls.optJSONArray("examples");
            if (examples != null) {
                for (int i = 0; i < examples.length(); i++) {
                    JSONObject ex = examples.getJSONObject(i);
                    LinearLayout card = new LinearLayout(this);
                    card.setOrientation(LinearLayout.VERTICAL);
                    card.setPadding(dp(12), dp(8), dp(12), dp(8));
                    card.setBackground(rounded(color("card"), dp(12)));
                    TextView t = new TextView(this);
                    t.setText(ex.optString("t", ""));
                    t.setTextSize(15);
                    t.setTextColor(color("text"));
                    card.addView(t);
                    TextView en = new TextView(this);
                    en.setText(ex.optString("en", ""));
                    en.setTextSize(13);
                    en.setTextColor(color("muted"));
                    card.addView(en);
                    LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
                    lp.setMargins(0, 0, 0, dp(6));
                    lessonView.addView(card, lp);
                }
            }

            // practice
            buildPractice(lessonView, ls, level);

            // mark complete
            Button complete = new Button(this);
            complete.setText("Mark lesson complete");
            complete.setAllCaps(false);
            complete.setBackground(rounded(color("primary"), dp(12)));
            complete.setTextColor(Color.WHITE);
            complete.setOnClickListener(v -> {
                String key = langCodes.get(langIndex) + "|" + levels[levelIndex] + "|" + lessonIndex;
                prefs.edit().putBoolean(key, true).putInt("xp", (xp += 10)).apply();
                // update xp display not needed
                showHome();
            });
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
            lp.setMargins(0, dp(12), 0, 0);
            lessonView.addView(complete, lp);

        } catch (Exception e) {
            TextView t = new TextView(this);
            t.setText("Error: " + e.getMessage());
            lessonView.addView(t);
        }
    }

    private void addCard(LinearLayout parent, String title, String body, int accent) {
        LinearLayout card = new LinearLayout(this);
        card.setOrientation(LinearLayout.VERTICAL);
        card.setPadding(dp(14), dp(12), dp(14), dp(12));
        card.setBackground(rounded(color("card"), dp(16)));
        TextView t = new TextView(this);
        t.setText(title);
        t.setTextSize(15);
        t.setTypeface(null, Typeface.BOLD);
        t.setTextColor(accent);
        card.addView(t);
        TextView b = new TextView(this);
        b.setText(body);
        b.setTextSize(14);
        b.setTextColor(color("text"));
        b.setPadding(0, dp(4), 0, 0);
        card.addView(b);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.setMargins(0, dp(8), 0, dp(8));
        parent.addView(card, lp);
    }

    private void buildPractice(LinearLayout parent, JSONObject lesson, JSONObject level) {
        try {
            JSONArray items = lesson.getJSONArray("items");
            if (items.length() < 2) return;
            // pick a target
            Random rnd = new Random();
            int targetIdx = rnd.nextInt(items.length());
            JSONObject target = items.getJSONObject(targetIdx);
            String correct = target.optString("en", "");

            // build 3 distractors
            ArrayList<String> options = new ArrayList<>();
            options.add(correct);
            // gather other en from level
            JSONArray allItems = new JSONArray();
            // collect from all lessons
            JSONArray lessons = level.getJSONArray("lessons");
            for (int i = 0; i < lessons.length(); i++) {
                JSONArray its = lessons.getJSONObject(i).getJSONArray("items");
                for (int j = 0; j < its.length(); j++) allItems.put(its.getJSONObject(j));
            }
            while (options.size() < 4 && allItems.length() > 0) {
                JSONObject cand = allItems.getJSONObject(rnd.nextInt(allItems.length()));
                String en = cand.optString("en", "");
                if (!en.equals(correct) && !options.contains(en)) options.add(en);
            }
            // shuffle
            java.util.Collections.shuffle(options);

            TextView h = new TextView(this);
            h.setText("Practice");
            h.setTextSize(16);
            h.setTypeface(null, Typeface.BOLD);
            h.setPadding(0, dp(8), 0, dp(4));
            parent.addView(h);

            TextView q = new TextView(this);
            q.setText("What does this mean?  " + target.optString("t", ""));
            q.setTextSize(14);
            q.setTextColor(color("text"));
            parent.addView(q);

            for (String opt : options) {
                Button b = new Button(this);
                b.setText(opt);
                b.setAllCaps(false);
                b.setOnClickListener(v -> {
                    if (opt.equals(correct)) {
                        b.setText(opt + "  (correct)");
                        b.setBackground(rounded(color("primary"), dp(10)));
                        b.setTextColor(Color.WHITE);
                    } else {
                        b.setText(opt + "  (wrong)");
                        b.setBackground(rounded(color("red"), dp(10)));
                        b.setTextColor(Color.WHITE);
                    }
                });
                LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
                lp.setMargins(0, dp(4), 0, 0);
                parent.addView(b, lp);
            }
        } catch (Exception ignored) {
        }
    }

    // ---------- QUIZ ----------

    private void openQuiz() {
        buildQuiz();
        showQuiz();
    }

    private void buildQuiz() {
        quizScroll = new ScrollView(this);
        quizView = new LinearLayout(this);
        quizView.setOrientation(LinearLayout.VERTICAL);
        quizView.setPadding(dp(12), dp(12), dp(12), dp(24));
        quizView.setBackgroundColor(color("bg"));
        quizScroll.addView(quizView);

        Button back = new Button(this);
        back.setText("< Back");
        back.setAllCaps(false);
        back.setOnClickListener(v -> showHome());
        quizView.addView(back);

        TextView h = new TextView(this);
        h.setText("Level quiz");
        h.setTextSize(20);
        h.setTypeface(null, Typeface.BOLD);
        quizView.addView(h);

        // build 5 questions
        try {
            JSONObject lang = languages.getJSONObject(langIndex);
            JSONObject level = lang.getJSONObject("levels").getJSONObject(levels[levelIndex]);
            JSONArray lessons = level.getJSONArray("lessons");
            ArrayList<JSONObject> all = new ArrayList<>();
            for (int i = 0; i < lessons.length(); i++) {
                JSONArray its = lessons.getJSONObject(i).getJSONArray("items");
                for (int j = 0; j < its.length(); j++) all.add(its.getJSONObject(j));
            }
            Random rnd = new Random();
            for (int qn = 0; qn < 5 && all.size() > 0; qn++) {
                JSONObject target = all.get(rnd.nextInt(all.size()));
                String correct = target.optString("en", "");
                ArrayList<String> opts = new ArrayList<>();
                opts.add(correct);
                while (opts.size() < 4) {
                    JSONObject c = all.get(rnd.nextInt(all.size()));
                    String en = c.optString("en", "");
                    if (!en.equals(correct) && !opts.contains(en)) opts.add(en);
                }
                java.util.Collections.shuffle(opts);

                TextView qq = new TextView(this);
                qq.setText((qn + 1) + ". What does \"" + target.optString("t", "") + "\" mean?");
                qq.setTextSize(14);
                qq.setPadding(0, dp(10), 0, dp(4));
                quizView.addView(qq);

                for (String opt : opts) {
                    Button b = new Button(this);
                    b.setText(opt);
                    b.setAllCaps(false);
                    b.setOnClickListener(v -> {
                        if (opt.equals(correct)) {
                            b.setText(opt + "  (correct)");
                            b.setBackground(rounded(color("primary"), dp(10)));
                            b.setTextColor(Color.WHITE);
                        } else {
                            b.setText(opt + "  (wrong)");
                            b.setBackground(rounded(color("red"), dp(10)));
                            b.setTextColor(Color.WHITE);
                        }
                    });
                    LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
                    lp.setMargins(0, dp(2), 0, 0);
                    quizView.addView(b, lp);
                }
            }

            Button done = new Button(this);
            done.setText("Finish");
            done.setAllCaps(false);
            done.setBackground(rounded(color("primary"), dp(12)));
            done.setTextColor(Color.WHITE);
            done.setOnClickListener(v -> {
                String key = langCodes.get(langIndex) + "|" + levels[levelIndex] + "|quiz";
                prefs.edit().putBoolean(key, true).putInt("xp", (xp += 25)).apply();
                showHome();
            });
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
            lp.setMargins(0, dp(12), 0, 0);
            quizView.addView(done, lp);

        } catch (Exception e) {
            TextView t = new TextView(this);
            t.setText("Error: " + e.getMessage());
            quizView.addView(t);
        }
    }

    // ---------- navigation ----------

    private void showHome() {
        container.removeAllViews();
        if (homeView == null) buildHome();
        // rebuild to refresh stats
        buildHome();
        container.addView(homeView);
    }

    private void showLesson() {
        container.removeAllViews();
        container.addView(lessonScroll);
    }

    private void showQuiz() {
        container.removeAllViews();
        container.addView(quizScroll);
    }

    // ---------- helpers ----------

    private int color(String name) {
        switch (name) {
            case "bg": return Color.parseColor("#F7F9FC");
            case "card": return Color.parseColor("#FFFFFF");
            case "primary": return Color.parseColor("#58CC02");
            case "blue": return Color.parseColor("#1CB0F6");
            case "purple": return Color.parseColor("#CE82FF");
            case "orange": return Color.parseColor("#FF9600");
            case "red": return Color.parseColor("#FF4B4B");
            case "text": return Color.parseColor("#3C3C3C");
            case "muted": return Color.parseColor("#777777");
            default: return Color.BLACK;
        }
    }

    private int dp(int v) {
        return (int) (v * getResources().getDisplayMetrics().density + 0.5f);
    }

    private GradientDrawable rounded(int color, int radius) {
        GradientDrawable gd = new GradientDrawable();
        gd.setColor(color);
        gd.setCornerRadius(radius);
        return gd;
    }

    @Override
    protected void onDestroy() {
        if (tts != null) {
            tts.stop();
            tts.shutdown();
        }
        super.onDestroy();
    }
}
