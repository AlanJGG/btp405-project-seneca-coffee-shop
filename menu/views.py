from rest_framework import generics
from rest_framework.response import Response
from rest_framework.decorators import api_view
from .models import Category, Product
from .serializers import CategorySerializer, ProductSerializer


@api_view(['GET'])
def api_root(request):
    """Overview of all available API endpoints."""
    return Response({
        'categories': request.build_absolute_uri('/api/categories/'),
        'products': request.build_absolute_uri('/api/products/'),
    })


class CategoryListView(generics.ListAPIView):
    """List all categories, each with their products nested inside."""
    queryset = Category.objects.prefetch_related('products').all()
    serializer_class = CategorySerializer


class CategoryDetailView(generics.RetrieveAPIView):
    """Get a single category with its products."""
    queryset = Category.objects.prefetch_related('products').all()
    serializer_class = CategorySerializer


class ProductListView(generics.ListAPIView):
    """List all available products. Filter by category with ?category=<id>"""
    serializer_class = ProductSerializer

    def get_queryset(self):
        queryset = Product.objects.filter(available=True).select_related('category')
        category_id = self.request.query_params.get('category')
        if category_id:
            queryset = queryset.filter(category__id=category_id)
        return queryset


class ProductDetailView(generics.RetrieveAPIView):
    """Get a single product by ID."""
    queryset = Product.objects.all()
    serializer_class = ProductSerializer

