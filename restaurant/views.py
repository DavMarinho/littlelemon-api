from django.contrib.auth.models import User, Group
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response

from .models import Category, MenuItem, Cart, Order, OrderItem
from .serializers import (
    CategorySerializer, MenuItemSerializer, UserSerializer,
    CartSerializer, OrderSerializer
)
from .permissions import IsManager, IsManagerOrAdmin, IsDeliveryCrew


# ───── CATEGORIES ─────

@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def categories(request):
    if request.method == 'GET':
        items = Category.objects.all()
        serializer = CategorySerializer(items, many=True)
        return Response(serializer.data)

    if request.method == 'POST':
        if not (request.user.is_staff or request.user.groups.filter(name='Manager').exists()):
            return Response({'detail': 'Not authorized.'}, status=status.HTTP_403_FORBIDDEN)
        serializer = CategorySerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# ───── MENU ITEMS ─────

@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def menu_items(request):
    if request.method == 'GET':
        items = MenuItem.objects.select_related('category').all()

        # filter by category
        category = request.query_params.get('category')
        if category:
            items = items.filter(category__title__icontains=category)

        # ordering
        ordering = request.query_params.get('ordering')
        if ordering:
            items = items.order_by(ordering)

        # pagination
        page = int(request.query_params.get('page', 1))
        per_page = int(request.query_params.get('per_page', 10))
        start = (page - 1) * per_page
        end = start + per_page
        items = items[start:end]

        serializer = MenuItemSerializer(items, many=True)
        return Response(serializer.data)

    if request.method == 'POST':
        if not (request.user.is_staff or request.user.groups.filter(name='Manager').exists()):
            return Response({'detail': 'Not authorized.'}, status=status.HTTP_403_FORBIDDEN)
        serializer = MenuItemSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET', 'PUT', 'PATCH', 'DELETE'])
@permission_classes([IsAuthenticated])
def single_menu_item(request, pk):
    try:
        item = MenuItem.objects.get(pk=pk)
    except MenuItem.DoesNotExist:
        return Response({'detail': 'Not found.'}, status=status.HTTP_404_NOT_FOUND)

    if request.method == 'GET':
        serializer = MenuItemSerializer(item)
        return Response(serializer.data)

    if not (request.user.is_staff or request.user.groups.filter(name='Manager').exists()):
        return Response({'detail': 'Not authorized.'}, status=status.HTTP_403_FORBIDDEN)

    if request.method in ['PUT', 'PATCH']:
        partial = request.method == 'PATCH'
        serializer = MenuItemSerializer(item, data=request.data, partial=partial)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    if request.method == 'DELETE':
        item.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


# ───── MANAGER GROUP ─────

@api_view(['GET', 'POST'])
@permission_classes([IsAdminUser])
def managers(request):
    group = Group.objects.get_or_create(name='Manager')[0]

    if request.method == 'GET':
        users = group.user_set.all()
        serializer = UserSerializer(users, many=True)
        return Response(serializer.data)

    if request.method == 'POST':
        username = request.data.get('username')
        try:
            user = User.objects.get(username=username)
            group.user_set.add(user)
            return Response({'detail': f'{username} added to Manager group.'}, status=status.HTTP_201_CREATED)
        except User.DoesNotExist:
            return Response({'detail': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)


@api_view(['DELETE'])
@permission_classes([IsAdminUser])
def remove_manager(request, pk):
    try:
        user = User.objects.get(pk=pk)
        group = Group.objects.get(name='Manager')
        group.user_set.remove(user)
        return Response({'detail': f'{user.username} removed from Manager group.'})
    except User.DoesNotExist:
        return Response({'detail': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)


# ───── DELIVERY CREW GROUP ─────

@api_view(['GET', 'POST'])
@permission_classes([IsManager])
def delivery_crew(request):
    group = Group.objects.get_or_create(name='Delivery Crew')[0]

    if request.method == 'GET':
        users = group.user_set.all()
        serializer = UserSerializer(users, many=True)
        return Response(serializer.data)

    if request.method == 'POST':
        username = request.data.get('username')
        try:
            user = User.objects.get(username=username)
            group.user_set.add(user)
            return Response({'detail': f'{username} added to Delivery Crew.'}, status=status.HTTP_201_CREATED)
        except User.DoesNotExist:
            return Response({'detail': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)


@api_view(['DELETE'])
@permission_classes([IsManager])
def remove_delivery_crew(request, pk):
    try:
        user = User.objects.get(pk=pk)
        group = Group.objects.get(name='Delivery Crew')
        group.user_set.remove(user)
        return Response({'detail': f'{user.username} removed from Delivery Crew.'})
    except User.DoesNotExist:
        return Response({'detail': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)


# ───── CART ─────

@api_view(['GET', 'POST', 'DELETE'])
@permission_classes([IsAuthenticated])
def cart(request):
    if request.method == 'GET':
        items = Cart.objects.filter(user=request.user).select_related('menuitem')
        serializer = CartSerializer(items, many=True)
        return Response(serializer.data)

    if request.method == 'POST':
        serializer = CartSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    if request.method == 'DELETE':
        Cart.objects.filter(user=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


# ───── ORDERS ─────

@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def orders(request):
    user = request.user
    is_manager = user.groups.filter(name='Manager').exists()
    is_delivery = user.groups.filter(name='Delivery Crew').exists()

    if request.method == 'GET':
        if user.is_staff or is_manager:
            order_list = Order.objects.all().prefetch_related('items__menuitem')
        elif is_delivery:
            order_list = Order.objects.filter(delivery_crew=user).prefetch_related('items__menuitem')
        else:
            order_list = Order.objects.filter(user=user).prefetch_related('items__menuitem')

        serializer = OrderSerializer(order_list, many=True)
        return Response(serializer.data)

    if request.method == 'POST':
        cart_items = Cart.objects.filter(user=user)
        if not cart_items.exists():
            return Response({'detail': 'Cart is empty.'}, status=status.HTTP_400_BAD_REQUEST)

        total = sum(item.price for item in cart_items)
        order = Order.objects.create(user=user, total=total)

        for cart_item in cart_items:
            OrderItem.objects.create(
                order=order,
                menuitem=cart_item.menuitem,
                quantity=cart_item.quantity,
                unit_price=cart_item.unit_price,
                price=cart_item.price,
            )

        cart_items.delete()
        serializer = OrderSerializer(order)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


@api_view(['GET', 'PUT', 'PATCH', 'DELETE'])
@permission_classes([IsAuthenticated])
def single_order(request, pk):
    try:
        order = Order.objects.get(pk=pk)
    except Order.DoesNotExist:
        return Response({'detail': 'Not found.'}, status=status.HTTP_404_NOT_FOUND)

    user = request.user
    is_manager = user.groups.filter(name='Manager').exists()
    is_delivery = user.groups.filter(name='Delivery Crew').exists()

    if request.method == 'GET':
        if order.user != user and not is_manager and not user.is_staff and order.delivery_crew != user:
            return Response({'detail': 'Not authorized.'}, status=status.HTTP_403_FORBIDDEN)
        serializer = OrderSerializer(order)
        return Response(serializer.data)

    if request.method == 'PATCH':
        # delivery crew can only update status
        if is_delivery:
            if order.delivery_crew != user:
                return Response({'detail': 'Not authorized.'}, status=status.HTTP_403_FORBIDDEN)
            order.status = request.data.get('status', order.status)
            order.save()
            return Response({'detail': 'Order updated.'})

        # manager can assign delivery crew and update status
        if is_manager or user.is_staff:
            delivery_crew_id = request.data.get('delivery_crew_id')
            if delivery_crew_id:
                try:
                    crew = User.objects.get(pk=delivery_crew_id)
                    order.delivery_crew = crew
                except User.DoesNotExist:
                    return Response({'detail': 'Delivery crew user not found.'}, status=status.HTTP_404_NOT_FOUND)
            order.status = request.data.get('status', order.status)
            order.save()
            return Response({'detail': 'Order updated.'})

        return Response({'detail': 'Not authorized.'}, status=status.HTTP_403_FORBIDDEN)

    if request.method == 'DELETE':
        if not (is_manager or user.is_staff):
            return Response({'detail': 'Not authorized.'}, status=status.HTTP_403_FORBIDDEN)
        order.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)