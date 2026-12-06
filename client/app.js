/* ===== Colour theme (paste at the END of style.css) =====
   Change the colours in one place: the variables below. */
:root {
  --main: #6c5ce7;          /* purple: buttons, header */
  --main-dark: #5a4bd6;
  --accent: #00b894;        /* green: my messages */
  --bg-1: #a29bfe;          /* background gradient */
  --bg-2: #74b9ff;
  --card: #ffffff;
  --their-msg: #f1f0ff;     /* other people's messages */
}

/* Login screen: gradient background and a white card */
body { background: linear-gradient(135deg, var(--bg-1), var(--bg-2)); }
#login-view {
  background: var(--card);
  border-radius: 16px;
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.15);
  margin-top: 60px;
}
#login-view h1 { color: var(--main); text-align: center; }
#auth-form input, #auth-form select { border: 1px solid #d6d3ff; border-radius: 10px; }
#auth-form button {
  border: none; border-radius: 10px; color: white; background: var(--main); cursor: pointer;
}
#auth-form button:hover { background: var(--main-dark); }
#auth-form button[value="register"] { background: var(--accent); }

/* Chat screen */
#chat-view { background: var(--card); }
#sidebar { background: #f8f7ff; }
#sidebar header { color: var(--main); font-weight: 600; }
#room-list li:hover { background: #ecebff; }
#room-list li.active { background: var(--main); color: white; }
.badge { background: #e17055; }

#chat header { background: var(--main); color: white; }
#chat header button { background: white; color: var(--main); border: none; border-radius: 8px; padding: 4px 10px; }
#messages { background: #fbfbff; }
.msg { background: var(--their-msg); }
.msg.mine { background: var(--accent); color: white; }
.msg.mine small { color: #e6fff8; }

#send-form button { background: var(--main); color: white; border: none; border-radius: 10px; }
#input { border: 1px solid #d6d3ff; border-radius: 10px; padding: 8px; }
#logout { background: #e17055; color: white; border: none; border-radius: 8px; padding: 4px 10px; }
