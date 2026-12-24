from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import Paginator
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, DeleteView, UpdateView

from blog.forms import CommentForm, PostForm, UserForm
from blog.mixins import AuthorRequiredMixin, CommentMixin, PostMixin
from blog.models import Category, Comment, Post
from core.constants import POSTS_BY_PAGE

User = get_user_model()


def get_page_obj(request: HttpRequest, queryset):
    paginator = Paginator(queryset, POSTS_BY_PAGE)
    return paginator.get_page(request.GET.get('page'))


def index(request: HttpRequest) -> HttpResponse:
    return render(
        request,
        'blog/index.html',
        {'page_obj': get_page_obj(request, Post.objects.published())},
    )


def post_detail(request: HttpRequest, post_id: int) -> HttpResponse:
    post = get_object_or_404(Post, pk=post_id)
    if request.user != post.author:
        post = get_object_or_404(Post.objects.published(), pk=post_id)
    return render(
        request,
        'blog/detail.html',
        {
            'post': post,
            'form': CommentForm(),
            'comments': post.comments.select_related('author'),
        },
    )


def category_posts(
    request: HttpRequest,
    category_slug: str,
) -> HttpResponse:
    category = get_object_or_404(
        Category,
        slug=category_slug,
        is_published=True,
    )
    return render(
        request,
        'blog/category.html',
        {
            'category': category,
            'page_obj': get_page_obj(request, category.posts.published()),
        },
    )


def profile(request: HttpRequest, username: str) -> HttpResponse:
    profile_user = get_object_or_404(User, username=username)
    posts = profile_user.posts.with_related()
    if request.user != profile_user:
        posts = profile_user.posts.published()
    return render(
        request,
        'blog/profile.html',
        {
            'profile': profile_user,
            'page_obj': get_page_obj(request, posts),
        },
    )


@login_required
def edit_profile(request: HttpRequest) -> HttpResponse:
    form = UserForm(request.POST or None, instance=request.user)
    if form.is_valid():
        form.save()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/user.html', {'form': form})


class UserRegistrationView(CreateView):
    form_class = UserCreationForm
    template_name = 'registration/registration_form.html'
    success_url = reverse_lazy('blog:index')


class PostCreateView(LoginRequiredMixin, PostMixin, CreateView):
    form_class = PostForm

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse(
            'blog:profile',
            kwargs={'username': self.request.user.username},
        )


class PostUpdateView(AuthorRequiredMixin, PostMixin, UpdateView):
    form_class = PostForm

    def get_success_url(self):
        return reverse(
            'blog:post_detail',
            kwargs={'post_id': self.object.pk},
        )


class PostDeleteView(AuthorRequiredMixin, PostMixin, DeleteView):
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form'] = PostForm(instance=self.object)
        return context

    def get_success_url(self):
        return reverse(
            'blog:profile',
            kwargs={'username': self.request.user.username},
        )


class CommentCreateView(LoginRequiredMixin, CreateView):
    model = Comment
    form_class = CommentForm
    template_name = 'blog/comment.html'

    def form_valid(self, form):
        form.instance.author = self.request.user
        form.instance.post = get_object_or_404(
            Post,
            pk=self.kwargs['post_id'],
        )
        return super().form_valid(form)

    def get_success_url(self):
        return reverse(
            'blog:post_detail',
            kwargs={'post_id': self.kwargs['post_id']},
        )


class CommentUpdateView(CommentMixin, UpdateView):
    form_class = CommentForm


class CommentDeleteView(CommentMixin, DeleteView):
    pass
