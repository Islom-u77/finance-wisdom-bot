import os
import json
import random
from datetime import datetime, timedelta
from collections import defaultdict
import telebot
from telebot import types

# Replace with your Telegram Bot Token from @BotFather
BOT_TOKEN = "8144070376:AAH9bpgKnn6D0O-aRMrHIX5XuriZtTZ4RsM"

bot = telebot.TeleBot(BOT_TOKEN)

# Data storage (in production, use a database)
user_data = defaultdict(lambda: {
    'transactions': [],
    'limits': {},
    'budgets': {'weekly': 0, 'monthly': 0},
    'last_quote_date': None
})

CATEGORIES = {
    'expense': ['Food', 'Transport', 'Shopping', 'Bills', 'Entertainment', 'Health', 'Other'],
    'income': ['Salary', 'Freelance', 'Investment', 'Gift', 'Other']
}

FINANCE_QUOTES = [
    "💡 Don't save what is left after spending, spend what is left after saving. - Warren Buffett",
    "💡 An investment in knowledge pays the best interest. - Benjamin Franklin",
    "💡 The habit of saving is itself an education; it fosters every virtue. - T.T. Munger",
    "💡 A budget is telling your money where to go instead of wondering where it went. - Dave Ramsey",
    "💡 It's not how much money you make, but how much money you keep. - Robert Kiyosaki",
    "💡 Compound interest is the eighth wonder of the world. - Albert Einstein",
    "💡 The goal isn't more money. The goal is living life on your terms.",
    "💡 Small expenses add up. Track everything to see where your money really goes.",
    "💡 Pay yourself first. Automate your savings before you spend.",
    "💡 The best time to start investing was yesterday. The next best time is today.",
    "💡 Financial freedom is available to those who learn about it and work for it. - Robert Kiyosaki",
    "💡 Every time you borrow money, you're robbing your future self. - Nathan W. Morris"
]

def save_data():
    """Save user data to file"""
    with open('finance_data.json', 'w') as f:
        json.dump(dict(user_data), f, indent=2, default=str)

def load_data():
    """Load user data from file"""
    global user_data
    try:
        with open('finance_data.json', 'r') as f:
            data = json.load(f)
            user_data = defaultdict(lambda: {
                'transactions': [],
                'limits': {},
                'budgets': {'weekly': 0, 'monthly': 0},
                'last_quote_date': None
            }, data)
    except FileNotFoundError:
        pass

def get_user_id(message):
    """Get user ID from message"""
    return str(message.from_user.id)

def send_daily_quote(chat_id):
    """Send daily finance quote"""
    user_id = str(chat_id)
    today = datetime.now().date().isoformat()
    
    if user_data[user_id]['last_quote_date'] != today:
        quote = random.choice(FINANCE_QUOTES)
        bot.send_message(chat_id, f"📚 Daily Finance Wisdom:\n\n{quote}")
        user_data[user_id]['last_quote_date'] = today
        save_data()

def calculate_balance(user_id):
    """Calculate current balance"""
    total_income = sum(t['amount'] for t in user_data[user_id]['transactions'] if t['type'] == 'income')
    total_expense = sum(t['amount'] for t in user_data[user_id]['transactions'] if t['type'] == 'expense')
    return total_income - total_expense

def get_period_expenses(user_id, days):
    """Get expenses for a period"""
    cutoff_date = datetime.now() - timedelta(days=days)
    expenses = [t for t in user_data[user_id]['transactions'] 
                if t['type'] == 'expense' and datetime.fromisoformat(t['date']) > cutoff_date]
    return sum(t['amount'] for t in expenses)

def check_limits(user_id):
    """Check spending limits and send alerts"""
    warnings = []
    
    # Check monthly limit
    if user_data[user_id]['budgets']['monthly'] > 0:
        monthly_spent = get_period_expenses(user_id, 30)
        monthly_limit = user_data[user_id]['budgets']['monthly']
        percentage = (monthly_spent / monthly_limit) * 100
        
        if percentage >= 90:
            warnings.append(f"⚠️ ALERT: You've spent {percentage:.1f}% of your monthly budget!")
        elif percentage >= 75:
            warnings.append(f"⚡ Warning: You've spent {percentage:.1f}% of your monthly budget")
    
    # Check weekly limit
    if user_data[user_id]['budgets']['weekly'] > 0:
        weekly_spent = get_period_expenses(user_id, 7)
        weekly_limit = user_data[user_id]['budgets']['weekly']
        percentage = (weekly_spent / weekly_limit) * 100
        
        if percentage >= 90:
            warnings.append(f"⚠️ ALERT: You've spent {percentage:.1f}% of your weekly budget!")
        elif percentage >= 75:
            warnings.append(f"⚡ Warning: You've spent {percentage:.1f}% of your weekly budget")
    
    # Check category limits
    for category, limit in user_data[user_id]['limits'].items():
        category_spent = sum(t['amount'] for t in user_data[user_id]['transactions'] 
                           if t['type'] == 'expense' and t['category'] == category 
                           and datetime.fromisoformat(t['date']) > datetime.now() - timedelta(days=30))
        percentage = (category_spent / limit) * 100
        
        if percentage >= 90:
            warnings.append(f"⚠️ {category}: {percentage:.1f}% of limit reached!")
    
    return warnings

@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    user_id = get_user_id(message)
    welcome_text = """
👋 Welcome to Personal Finance Manager!

📊 *Available Commands:*

💰 *Transactions:*
/income - Add income
/expense - Add expense
/balance - View current balance

📈 *Budgets & Limits:*
/setbudget - Set weekly/monthly budget
/setlimit - Set category spending limit
/limits - View all limits

📊 *Reports:*
/today - Today's summary
/week - Weekly report
/month - Monthly report
/categories - Spending by category

💡 *Other:*
/quote - Get finance wisdom
/help - Show this message

Just start adding your transactions to track your finances!
"""
    bot.reply_to(message, welcome_text, parse_mode='Markdown')
    send_daily_quote(message.chat.id)

@bot.message_handler(commands=['income'])
def add_income(message):
    msg = bot.reply_to(message, "💵 Enter income amount:")
    bot.register_next_step_handler(msg, process_income_amount)

def process_income_amount(message):
    try:
        amount = float(message.text)
        if amount <= 0:
            bot.reply_to(message, "❌ Amount must be positive!")
            return
        
        markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, row_width=2)
        for cat in CATEGORIES['income']:
            markup.add(types.KeyboardButton(cat))
        
        msg = bot.reply_to(message, "📂 Select income category:", reply_markup=markup)
        bot.register_next_step_handler(msg, process_income_category, amount)
    except ValueError:
        bot.reply_to(message, "❌ Please enter a valid number!")

def process_income_category(message, amount):
    category = message.text
    user_id = get_user_id(message)
    
    transaction = {
        'type': 'income',
        'amount': amount,
        'category': category,
        'date': datetime.now().isoformat(),
        'description': f'{category} income'
    }
    
    user_data[user_id]['transactions'].append(transaction)
    save_data()
    
    balance = calculate_balance(user_id)
    bot.reply_to(message, 
                 f"✅ Income added!\n\n💵 Amount: ${amount:,.2f}\n📂 Category: {category}\n💰 New Balance: ${balance:,.2f}",
                 reply_markup=types.ReplyKeyboardRemove())

@bot.message_handler(commands=['expense'])
def add_expense(message):
    msg = bot.reply_to(message, "💳 Enter expense amount:")
    bot.register_next_step_handler(msg, process_expense_amount)

def process_expense_amount(message):
    try:
        amount = float(message.text)
        if amount <= 0:
            bot.reply_to(message, "❌ Amount must be positive!")
            return
        
        markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, row_width=2)
        for cat in CATEGORIES['expense']:
            markup.add(types.KeyboardButton(cat))
        
        msg = bot.reply_to(message, "📂 Select expense category:", reply_markup=markup)
        bot.register_next_step_handler(msg, process_expense_category, amount)
    except ValueError:
        bot.reply_to(message, "❌ Please enter a valid number!")

def process_expense_category(message, amount):
    category = message.text
    user_id = get_user_id(message)
    
    transaction = {
        'type': 'expense',
        'amount': amount,
        'category': category,
        'date': datetime.now().isoformat(),
        'description': f'{category} expense'
    }
    
    user_data[user_id]['transactions'].append(transaction)
    save_data()
    
    balance = calculate_balance(user_id)
    warnings = check_limits(user_id)
    
    response = f"✅ Expense recorded!\n\n💳 Amount: ${amount:,.2f}\n📂 Category: {category}\n💰 Balance: ${balance:,.2f}"
    
    if warnings:
        response += "\n\n" + "\n".join(warnings)
    
    # Calculate remaining budget
    if user_data[user_id]['budgets']['monthly'] > 0:
        monthly_spent = get_period_expenses(user_id, 30)
        remaining = user_data[user_id]['budgets']['monthly'] - monthly_spent
        response += f"\n\n📊 Monthly budget remaining: ${remaining:,.2f}"
    
    bot.reply_to(message, response, reply_markup=types.ReplyKeyboardRemove())
    send_daily_quote(message.chat.id)

@bot.message_handler(commands=['balance'])
def show_balance(message):
    user_id = get_user_id(message)
    balance = calculate_balance(user_id)
    
    total_income = sum(t['amount'] for t in user_data[user_id]['transactions'] if t['type'] == 'income')
    total_expense = sum(t['amount'] for t in user_data[user_id]['transactions'] if t['type'] == 'expense')
    
    response = f"""
💰 *Financial Overview*

📈 Total Income: ${total_income:,.2f}
📉 Total Expenses: ${total_expense:,.2f}
━━━━━━━━━━━━━━━━━
💵 Current Balance: ${balance:,.2f}
"""
    bot.reply_to(message, response, parse_mode='Markdown')

@bot.message_handler(commands=['setbudget'])
def set_budget(message):
    markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, row_width=2)
    markup.add(types.KeyboardButton('Weekly'), types.KeyboardButton('Monthly'))
    
    msg = bot.reply_to(message, "📊 Select budget period:", reply_markup=markup)
    bot.register_next_step_handler(msg, process_budget_period)

def process_budget_period(message):
    period = message.text.lower()
    if period not in ['weekly', 'monthly']:
        bot.reply_to(message, "❌ Invalid period!", reply_markup=types.ReplyKeyboardRemove())
        return
    
    msg = bot.reply_to(message, f"💵 Enter {period} budget amount:", reply_markup=types.ReplyKeyboardRemove())
    bot.register_next_step_handler(msg, process_budget_amount, period)

def process_budget_amount(message, period):
    try:
        amount = float(message.text)
        if amount <= 0:
            bot.reply_to(message, "❌ Amount must be positive!")
            return
        
        user_id = get_user_id(message)
        user_data[user_id]['budgets'][period] = amount
        save_data()
        
        bot.reply_to(message, f"✅ {period.capitalize()} budget set to ${amount:,.2f}")
    except ValueError:
        bot.reply_to(message, "❌ Please enter a valid number!")

@bot.message_handler(commands=['setlimit'])
def set_limit(message):
    markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, row_width=2)
    for cat in CATEGORIES['expense']:
        markup.add(types.KeyboardButton(cat))
    
    msg = bot.reply_to(message, "📂 Select category for limit:", reply_markup=markup)
    bot.register_next_step_handler(msg, process_limit_category)

def process_limit_category(message):
    category = message.text
    msg = bot.reply_to(message, f"💵 Enter monthly limit for {category}:", reply_markup=types.ReplyKeyboardRemove())
    bot.register_next_step_handler(msg, process_limit_amount, category)

def process_limit_amount(message, category):
    try:
        amount = float(message.text)
        if amount <= 0:
            bot.reply_to(message, "❌ Amount must be positive!")
            return
        
        user_id = get_user_id(message)
        user_data[user_id]['limits'][category] = amount
        save_data()
        
        bot.reply_to(message, f"✅ Monthly limit for {category} set to ${amount:,.2f}")
    except ValueError:
        bot.reply_to(message, "❌ Please enter a valid number!")

@bot.message_handler(commands=['limits'])
def show_limits(message):
    user_id = get_user_id(message)
    
    response = "📊 *Your Spending Limits*\n\n"
    
    if user_data[user_id]['budgets']['weekly'] > 0:
        weekly_spent = get_period_expenses(user_id, 7)
        response += f"📅 Weekly Budget: ${user_data[user_id]['budgets']['weekly']:,.2f}\n"
        response += f"   Spent: ${weekly_spent:,.2f}\n\n"
    
    if user_data[user_id]['budgets']['monthly'] > 0:
        monthly_spent = get_period_expenses(user_id, 30)
        response += f"📆 Monthly Budget: ${user_data[user_id]['budgets']['monthly']:,.2f}\n"
        response += f"   Spent: ${monthly_spent:,.2f}\n\n"
    
    if user_data[user_id]['limits']:
        response += "📂 *Category Limits (Monthly):*\n"
        for cat, limit in user_data[user_id]['limits'].items():
            spent = sum(t['amount'] for t in user_data[user_id]['transactions'] 
                       if t['type'] == 'expense' and t['category'] == cat 
                       and datetime.fromisoformat(t['date']) > datetime.now() - timedelta(days=30))
            percentage = (spent / limit) * 100 if limit > 0 else 0
            response += f"\n{cat}: ${spent:,.2f} / ${limit:,.2f} ({percentage:.1f}%)"
    else:
        response += "\nNo category limits set. Use /setlimit to add them."
    
    bot.reply_to(message, response, parse_mode='Markdown')

@bot.message_handler(commands=['today'])
def today_summary(message):
    user_id = get_user_id(message)
    today = datetime.now().date()
    
    today_transactions = [t for t in user_data[user_id]['transactions'] 
                         if datetime.fromisoformat(t['date']).date() == today]
    
    income = sum(t['amount'] for t in today_transactions if t['type'] == 'income')
    expense = sum(t['amount'] for t in today_transactions if t['type'] == 'expense')
    
    response = f"""
📅 *Today's Summary ({today.strftime('%B %d, %Y')})*

📈 Income: ${income:,.2f}
📉 Expenses: ${expense:,.2f}
━━━━━━━━━━━━━━━━━
💵 Net: ${income - expense:,.2f}

Total transactions: {len(today_transactions)}
"""
    bot.reply_to(message, response, parse_mode='Markdown')

@bot.message_handler(commands=['week'])
def week_summary(message):
    user_id = get_user_id(message)
    week_ago = datetime.now() - timedelta(days=7)
    
    week_transactions = [t for t in user_data[user_id]['transactions'] 
                        if datetime.fromisoformat(t['date']) > week_ago]
    
    income = sum(t['amount'] for t in week_transactions if t['type'] == 'income')
    expense = sum(t['amount'] for t in week_transactions if t['type'] == 'expense')
    
    response = f"""
📊 *Weekly Summary (Last 7 Days)*

📈 Income: ${income:,.2f}
📉 Expenses: ${expense:,.2f}
━━━━━━━━━━━━━━━━━
💵 Net: ${income - expense:,.2f}

Total transactions: {len(week_transactions)}
"""
    
    if user_data[user_id]['budgets']['weekly'] > 0:
        budget = user_data[user_id]['budgets']['weekly']
        remaining = budget - expense
        response += f"\n📊 Budget: ${budget:,.2f}\n💰 Remaining: ${remaining:,.2f}"
    
    bot.reply_to(message, response, parse_mode='Markdown')

@bot.message_handler(commands=['month'])
def month_summary(message):
    user_id = get_user_id(message)
    month_ago = datetime.now() - timedelta(days=30)
    
    month_transactions = [t for t in user_data[user_id]['transactions'] 
                         if datetime.fromisoformat(t['date']) > month_ago]
    
    income = sum(t['amount'] for t in month_transactions if t['type'] == 'income')
    expense = sum(t['amount'] for t in month_transactions if t['type'] == 'expense')
    
    response = f"""
📊 *Monthly Summary (Last 30 Days)*

📈 Income: ${income:,.2f}
📉 Expenses: ${expense:,.2f}
━━━━━━━━━━━━━━━━━
💵 Net: ${income - expense:,.2f}

Total transactions: {len(month_transactions)}
"""
    
    if user_data[user_id]['budgets']['monthly'] > 0:
        budget = user_data[user_id]['budgets']['monthly']
        remaining = budget - expense
        response += f"\n📊 Budget: ${budget:,.2f}\n💰 Remaining: ${remaining:,.2f}"
    
    bot.reply_to(message, response, parse_mode='Markdown')

@bot.message_handler(commands=['categories'])
def categories_summary(message):
    user_id = get_user_id(message)
    month_ago = datetime.now() - timedelta(days=30)
    
    expenses_by_category = defaultdict(float)
    for t in user_data[user_id]['transactions']:
        if t['type'] == 'expense' and datetime.fromisoformat(t['date']) > month_ago:
            expenses_by_category[t['category']] += t['amount']
    
    if not expenses_by_category:
        bot.reply_to(message, "No expenses recorded in the last 30 days.")
        return
    
    total = sum(expenses_by_category.values())
    
    response = "📊 *Spending by Category (Last 30 Days)*\n\n"
    for cat, amount in sorted(expenses_by_category.items(), key=lambda x: x[1], reverse=True):
        percentage = (amount / total) * 100
        response += f"{cat}: ${amount:,.2f} ({percentage:.1f}%)\n"
    
    response += f"\n━━━━━━━━━━━━━━━━━\nTotal: ${total:,.2f}"
    
    bot.reply_to(message, response, parse_mode='Markdown')

@bot.message_handler(commands=['quote'])
def send_quote(message):
    send_daily_quote(message.chat.id)

# Load data on startup
load_data()

# Start the bot
if __name__ == '__main__':
    print("Bot is running...")
    bot.infinity_polling()