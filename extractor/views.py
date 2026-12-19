import os
import uuid
import json
from pypdf import PdfReader
from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.files.storage import FileSystemStorage
from django.conf import settings
from .keyword_extractor import extract_keywords
from .models import ExtractionHistory


def register_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Account created successfully!')
            return redirect('index')
    else:
        form = UserCreationForm()
    return render(request, 'register.html', {'form': form})


def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                return redirect('index')
    else:
        form = AuthenticationForm()
    return render(request, 'login.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('login')


def extract_text_from_file(uploaded_file):
    """Read text from .txt or .pdf file."""
    filename = uploaded_file.name.lower()
    text = ''
    original_name = uploaded_file.name

    if filename.endswith('.txt'):
        try:
            text = uploaded_file.read().decode('utf-8', errors='ignore')
        except Exception:
            text = ''

    elif filename.endswith('.pdf'):
        try:
            reader = PdfReader(uploaded_file)
            pages_text = []
            for page in reader.pages:
                pages_text.append(page.extract_text() or '')
            text = '\n'.join(pages_text)
        except Exception:
            text = ''

    return text, original_name


@login_required
def index(request):
    return render(request, 'index.html', {
        'top_n_default': settings.DEFAULT_TOP_N,
        'threshold_default': settings.DEFAULT_THRESHOLD,
        'history_count': ExtractionHistory.objects.filter(user=request.user).count()
    })


@login_required
def extract_view(request):
    if request.method != 'POST':
        return redirect('index')

    text = ''
    original_filename = ''

    uploaded_file = request.FILES.get('article_file')
    if uploaded_file:
        if uploaded_file.name.lower().endswith(('.txt', '.pdf')):
            text, original_filename = extract_text_from_file(uploaded_file)

    if not text.strip():
        text = request.POST.get('article_text', '')
        original_filename = 'Pasted Text'

    if not text.strip():
        return render(request, 'index.html', {
            'error': 'Please provide a valid article text or upload a .txt / .pdf file.',
            'top_n_default': settings.DEFAULT_TOP_N,
            'threshold_default': settings.DEFAULT_THRESHOLD,
        })

    top_n = int(request.POST.get('top_n', settings.DEFAULT_TOP_N))
    threshold = float(request.POST.get('threshold', settings.DEFAULT_THRESHOLD))

    keywords = extract_keywords(text, top_n=top_n, threshold=threshold)

    # Save in SQLite history
    ExtractionHistory.objects.create(
        user=request.user,
        original_filename=original_filename,
        input_text=text[:5000],
        keywords_json=keywords,
        top_n=top_n,
        threshold=threshold,
    )

    # Prepare chart-ready arrays
    keyword_labels = [w for w, s in keywords]
    keyword_scores = [s for w, s in keywords]

    return render(request, 'result.html', {
        'keywords': keywords,
        'keyword_labels_json': json.dumps(keyword_labels, ensure_ascii=False),
        'keyword_scores_json': json.dumps(keyword_scores),
        'text_preview': text[:700],
        'top_n': top_n,
        'threshold': threshold,
        'original_filename': original_filename,
    })


@login_required
def history_view(request):
    items = ExtractionHistory.objects.filter(user=request.user)
    return render(request, 'history.html', {'items': items})